"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { ArrowUp, Mic, Paperclip, X, FileAudio, Square, Languages, Lightbulb, PenLine } from "lucide-react";
import VoiceArt from "./VoiceArt";
import { APP_CONFIG } from "@/lib/config";

const starters = [
  { label: "Translate", Icon: Languages, prompt: "Translate this into Hindi and explain the pronunciation: " },
  { label: "Brainstorm", Icon: Lightbulb, prompt: "Help me brainstorm three original ideas for " },
  { label: "Write", Icon: PenLine, prompt: "Help me write a clear, friendly message about " },
];

interface ComposerProps {
  disabled: boolean;
  welcome: boolean;
  visible: boolean;
  onText: (text: string) => Promise<boolean>;
  onAudio: (file: File) => Promise<boolean>;
  children: ReactNode;
}

function AudioPreview({ file }: { file: File }) {
  const player = useRef<HTMLAudioElement>(null);
  useEffect(() => {
    const url = URL.createObjectURL(file);
    if (player.current) player.current.src = url;
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return <audio ref={player} aria-label="Preview audio" controls preload="metadata" />;
}

export default function LiveComposer({ disabled, welcome, visible, onText, onAudio, children }: ComposerProps) {
  const [draft, setDraft] = useState("");
  const [recording, setRecording] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const alive = useRef(false);
  const session = useRef(0);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const upload = useRef<HTMLInputElement>(null);
  const locked = disabled || recording || waiting;

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      if (recorder.current?.state === "recording") recorder.current.stop();
      stream.current?.getTracks().forEach(t => t.stop());
    };
  }, []);

  useEffect(() => {
    if (visible) return;
    session.current += 1;
    if (recorder.current?.state === "recording") recorder.current.stop();
  }, [visible]);

  useEffect(() => {
    if (!recording) return;
    const start = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 500);
    const limit = setTimeout(() => {
      if (recorder.current?.state === "recording") recorder.current.stop();
    }, 120000);
    return () => { clearTimeout(limit); clearInterval(timer); };
  }, [recording]);

  function attach(audio: File) {
    if (!audio.size || audio.size > APP_CONFIG.maxAudioUploadMB * 1024 * 1024) {
      setError(`Choose a nonempty audio file up to ${APP_CONFIG.maxAudioUploadMB} MB.`);
      return;
    }
    setFile(audio);
    setError("");
  }

  async function start() {
    if (locked || file) return;
    const request = session.current;
    setWaiting(true);
    setError("");
    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
        throw new Error("Recording needs microphone support on HTTPS or localhost. You can upload audio instead.");
      }
      const input = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!alive.current || request !== session.current) { input.getTracks().forEach(t => t.stop()); return; }
      stream.current = input;
      const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find(t => MediaRecorder.isTypeSupported(t));
      const rec = new MediaRecorder(input, mime ? { mimeType: mime } : undefined);
      recorder.current = rec;
      const chunks: Blob[] = [];
      rec.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      rec.onstop = () => {
        input.getTracks().forEach(t => t.stop());
        if (!alive.current) return;
        setRecording(false);
        attach(new File(chunks, rec.mimeType.includes("mp4") ? "recording.m4a" : "recording.webm", { type: rec.mimeType }));
      };
      rec.start();
      setElapsed(0);
      setRecording(true);
    } catch (e) {
      stream.current?.getTracks().forEach(t => t.stop());
      setError(e instanceof DOMException && e.name === "NotAllowedError"
        ? "Microphone access was denied. Allow access in your browser or upload a recording."
        : e instanceof Error ? e.message : "Microphone unavailable.");
    } finally { setWaiting(false); }
  }

  async function send() {
    if (locked) return;
    setError("");
    if (file) {
      if (await onAudio(file)) setFile(null);
    } else if (draft.trim() && await onText(draft.trim())) setDraft("");
  }

  return (
    <div className={`vox-composer-wrap${recording ? " is-recording" : ""}`}>
      {welcome && <div className="vox-intro">
        <VoiceArt />
        <h1>{recording ? "Listening…" : file ? "Ready to listen" : "How can I help?"}</h1>
        <p>{recording ? "Stop when you’re done to preview your recording." : file ? "Preview the audio before sending it to your model." : "Speak, upload audio, or type a message."}</p>
      </div>}
      <div className="vox-draft-area">
        {children}
        {error && <p className="vox-alert" role="alert">{error}</p>}
        <div className="vox-composer">
          {file ? <div className="vox-file">
            <FileAudio size={19} /><span className="truncate">{file.name}</span>
            <button type="button" className="vox-tool" aria-label="Discard audio" disabled={disabled} onClick={() => { setFile(null); setError(""); }}><X size={18}/></button>
            <AudioPreview file={file} />
          </div> : recording ? (
            <div className="vox-clock" role="status">Recording · {Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2,"0")} / 2:00</div>
          ) : <textarea ref={inputRef} aria-label="Enter your message" placeholder="Message VoxEval AI…" rows={2}
            maxLength={10000} value={draft} disabled={locked}
            onChange={e => setDraft(e.target.value)}
            onKeyDown={e => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                void send();
              }
            }} />}
          <div className="vox-controls">
            <input ref={upload} type="file" hidden aria-label="Upload audio" accept="audio/*,.webm,.m4a,.mp4"
              disabled={locked} onChange={e => { const a = e.target.files?.[0]; if (a) attach(a); e.target.value = ""; }} />
            <button type="button" className="vox-attach" onClick={() => upload.current?.click()} disabled={locked}>
              <Paperclip size={17} />{file ? "Replace audio" : "Upload audio"}
            </button>
            <div className="flex-1" />
            {!file && <button className="vox-record" type="button" disabled={!recording && locked}
              aria-label={recording ? "Stop recording" : "Record microphone"} title={recording ? "Stop recording" : "Record microphone"}
              onClick={() => recording ? recorder.current?.stop() : void start()}>
              {recording ? <Square size={16} fill="currentColor"/> : <Mic size={19} />}
              <span>{recording ? "Stop" : waiting ? "Waiting…" : "Voice"}</span>
            </button>}
            <button type="button" className="vox-send" aria-label={file ? "Send audio" : "Send message"} title={file ? "Send audio" : "Send message"}
              disabled={locked || (!file && !draft.trim())} onClick={() => void send()}><ArrowUp size={22} strokeWidth={2.4} /></button>
          </div>
        </div>
        {welcome && !file && !recording && <div className="vox-starters" aria-hidden={!!draft}>
          {starters.map(({ Icon, label, prompt }) =>
            <button type="button" key={label} disabled={locked} onClick={() => { setDraft(prompt); inputRef.current?.focus(); }}>
              <Icon size={16} />{label}
            </button>)}
        </div>}
      </div>
    </div>
  );
}
