# VoxEval AI Research

Drive Lab evaluates two-turn corrections in a closed, simulated car assistant. It compares the exact same history with an intended second instruction, a clean-speech transcript and a noisy transcript. It also supports deliberate text edits. This independent student project has no affiliation with IIT Bombay or Hyundai.

## Start with one case

On the prepared Windows machine, double-click **Start-Research.cmd** and open [Drive Lab](http://127.0.0.1:3157/drive). Use Rules and Edit text for the first run. Click Copy original, run, then insert an error and repeat. Choose Qwen and Piper voice to try real local model inference with synthetic English speech.

- [Step-by-step guide with code, math and exercises](docs/LEARN-DRIVE-LAB.md)
- [Interactive pilot report](frontend/public/drive-pilot.html) opens offline in a browser. The live app also links to it.
- [Twenty synthetic example runs and summary](docs/pilot-english/summary.json)
- [API documentation when running](http://127.0.0.1:8157/docs)

The research app uses its own data directory, isolated browser origin and separate ports. The original Studio, Evaluation, Benchmarks and Validation tabs remain available. Drive Lab is a web feature. The inherited mobile source is included for reference. The research launcher only binds to loopback.

## Set up the source ZIP on a new machine

Extract into a short path, for example C:\Projects\VoxEvalAI-Research. This source archive excludes dependencies, compiled output, model weights, recordings, private environment variables and the local database. On this machine the prepared folder already has the web and Python dependencies.

The tested environment used 64-bit Python 3.13.5, Node 26.5.1 and Windows. Open PowerShell in the extracted project.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Push-Location frontend
npm.cmd ci
Pop-Location
.\Start-Research.cmd
```

The first launch builds the site. After frontend edits close the research launcher, then restart it with `.\Start-Research.cmd --build`. In development, run `.\.venv\Scripts\python.exe research_server.py` in one terminal and `npm.cmd run dev` in frontend in another. The research server initializes SQLite and uses PyAV when the FFmpeg tools are unavailable.

### Optional model setup on a fresh machine

Rules with text works without downloaded model weights. The web app lists installed local Ollama models. For the speech pilot start Ollama, load the default model, cache Whisper and install the English Piper voice. Downloads require network access. Check voice licensing before distributing any model. Use PowerShell from the project root.

```powershell
ollama pull qwen2.5:3b
.\.venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
New-Item -ItemType Directory -Force models\piper
Push-Location models\piper
..\..\.venv\Scripts\python.exe -m piper.download_voices en_US-lessac-medium
Pop-Location
```

Alternatively place your own en_US-lessac-medium.onnx and matching .onnx.json file under models/piper. Start or reload the research app after setup. If the Ollama health indicator is offline you can still use the Rules engine. All interactive speech processing is local.

## Experiments

Keep the API running. Each batch writes a manifest and one JSON per case. Repeating the command resumes that directory. Use a fresh output directory for a new trial. Re-synthesizing audio can change transcripts, so the checked-in pilot is a recorded example.

```powershell
.\.venv\Scripts\python.exe -m scripts.drive_batch --engine ollama --limit 2 --out reports/generated/quick
.\.venv\Scripts\python.exe -m scripts.drive_batch --engine ollama --snr 10 --out reports/generated/english-01
.\.venv\Scripts\python.exe -m scripts.drive_report reports/generated/english-01 --output reports/generated/english-01/report.html
.\.venv\Scripts\python.exe -m pytest tests/test_drive_lab.py -q
```

For a paired English and Hinglish study prepare 40 consented WAV files named by case ID, such as navigation-1-english.wav and navigation-1-hinglish.wav. Read only the follow-up line. GET /api/v1/drive/cases returns all IDs and scripts. Use mono or stereo PCM16 WAV, 8–48 kHz, 0.25–25 seconds and 6 MiB maximum. A separate background WAV can supply real ambient sound.

```powershell
.\.venv\Scripts\python.exe -m scripts.drive_batch --engine ollama --language English Hinglish --recordings datasets/raw/speech --background datasets/raw/cabin.wav --out reports/generated/paired-01
```

This plan yields 120 condition outcomes across 20 scenario families. Analyze by family and speaker. The report generator is deliberately limited to synthetic English Ollama trials with Gaussian noise. Never publish human recordings or identifiable transcripts by default. The research database stores text and results in data/voxeval.db. The copied source keeps private files out of version control.

## Pilot limitations

The saved pilot used Qwen2.5 3B, Whisper base, a single English Piper voice and 10 dB Gaussian noise. Correct final states were 19/20 with text, 17/20 with clean synthetic speech and 14/20 with noisy speech. Literal rules on the same transcripts scored 20/20, 17/20 and 13/20. The rules share vocabulary with the scripts. Neither score measures real-world driver performance.

See the [base project notes](docs/BASE-PROJECT.md) for historical context only. Their paths, launch commands, mobile instructions and ports describe the earlier version. Use the steps above for this copy.
