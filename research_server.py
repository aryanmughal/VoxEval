"""Run a loopback-only API with an isolated SQLite database and a PyAV fallback."""
import json
import os
import shutil
import time
from pathlib import Path

def serve():
    root = Path(__file__).resolve().parent
    os.chdir(root)
    os.environ.update(TTS_MODEL_DIRECTORY=str(root/"models"/"piper"), TTS_OUTPUT_DIRECTORY=str(root/"data"/"tts"),
                      OLLAMA_BASE_URL="http://127.0.0.1:11434", DEBUG="false")
    import uvicorn
    from backend.app.services.audio_service import audio_service, AudioValidationError
    from backend.app.core.config import settings
    from backend.app.db.database import initialize_database
    from backend.app.main import app
    initialize_database()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        import av, wave
        def process(cmd):
            probing=cmd[0]=="ffprobe"
            source=cmd[-1] if probing else cmd[cmd.index("-i")+1]
            limit=settings.audio_max_duration_seconds
            rate=settings.audio_sample_rate
            started=time.monotonic()
            try:
                with av.open(str(source),options={"protocol_whitelist":"file,pipe"}) as container:
                    stream=container.streams.audio[0]
                    def checked_frames():
                        elapsed=0.0
                        for frame in container.decode(stream):
                            elapsed+=frame.samples/frame.sample_rate
                            if elapsed>limit or time.monotonic()-started>settings.audio_processing_timeout:
                                raise AudioValidationError("Audio is too long to process.")
                            yield frame
                    if probing:
                        duration=sum(f.samples/f.sample_rate for f in checked_frames())
                        return json.dumps({"format":{"duration":duration},"streams":[{
                            "sample_rate":stream.codec_context.sample_rate,
                            "channels":stream.codec_context.channels}]})
                    sampler=av.AudioResampler(format="s16",layout="mono",rate=rate)
                    with wave.open(str(cmd[-1]),"wb") as out:
                        out.setparams((1,2,rate,0,"NONE","not compressed"))
                        for frame in checked_frames():
                            for data in sampler.resample(frame):
                                out.writeframesraw(data.to_ndarray().tobytes())
                        for data in sampler.resample(None):
                            out.writeframesraw(data.to_ndarray().tobytes())
                    return ""
            except (OSError,ValueError,IndexError,ZeroDivisionError,av.error.FFmpegError) as exc:
                raise AudioValidationError("Audio could not be decoded. Check format and duration.") from exc
        audio_service.execute_command=process
    uvicorn.run(app,host="127.0.0.1",port=8157,access_log=False)


if __name__ == "__main__":
    serve()
