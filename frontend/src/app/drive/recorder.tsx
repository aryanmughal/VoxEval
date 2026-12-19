"use client";

import { Mic, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";

// Decode the browser's container locally, then write a small PCM WAV.
async function wav(blob: Blob) {
  const context = new AudioContext({ sampleRate: 16000 });
  try {
    const decoded = await context.decodeAudioData(await blob.arrayBuffer());
    const samples = decoded.getChannelData(0);
    const data = new DataView(new ArrayBuffer(44 + samples.length * 2));
    function tag(offset: number, word: string) {
      for (let i=0; i<word.length; i++) data.setUint8(offset+i, word.charCodeAt(i));
    }
    tag(0, "RIFF"); data.setUint32(4, data.byteLength - 8, true); tag(8,"WAVEfmt ");
    data.setUint32(16, 16, true); data.setUint16(20, 1, true); data.setUint16(22, 1, true);
    data.setUint32(24, decoded.sampleRate, true); data.setUint32(28, decoded.sampleRate*2, true);
    data.setUint16(32, 2, true); data.setUint16(34, 16, true); tag(36, "data");
    data.setUint32(40, samples.length*2, true);
    samples.forEach((x, i) => data.setInt16(44 + 2*i, Math.round(Math.min(1,Math.max(-1,x))*32767), true));
    return new File([data], "microphone.wav", {type:"audio/wav"});
  } finally { await context.close(); }
}

export default function Recorder({ onClip }: { onClip: (file:File | null) => void }) {
  const recorder = useRef<MediaRecorder | null>(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      recorder.current?.stream.getTracks().forEach(t=>t.stop());
    };
  }, []);
  async function toggle() {
    if (recorder.current?.state === "recording") { recorder.current.stop(); return; }
    onClip(null); setError(""); setStatus("starting");
    let stream: MediaStream | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio:true });
      if (!mounted.current) { stream.getTracks().forEach(t=>t.stop()); return; }
      const mic = new MediaRecorder(stream);
      recorder.current = mic;
      const chunks: Blob[] = [];
      mic.ondataavailable = e => chunks.push(e.data);
      const timer = window.setTimeout(()=>{ if (mic.state === "recording") mic.stop(); }, 20000);
      mic.onstop = async () => {
        clearTimeout(timer);
        mic.stream.getTracks().forEach(t=>t.stop());
        if (!mounted.current) return;
        setStatus("saving");
        try {
          const file = await wav(new Blob(chunks, {type: mic.mimeType}));
          if (mounted.current) onClip(file);
        } catch { setError("Could not decode this clip. Try a WAV upload."); }
        finally { setStatus("idle"); }
      };
      mic.start(); setStatus("recording");
    } catch {
      stream?.getTracks().forEach(t=>t.stop());
      setStatus("idle"); setError("Microphone unavailable. You can still upload a WAV.");
    }
  }
  return <>
    <button type="button" className="dl-quiet" onClick={toggle} disabled={status==="starting" || status==="saving"}>
      {status==="recording" ? <><Square size={15}/> Stop recording</> : <><Mic size={15}/> Record correction</>}
    </button>
    {error && <p role="alert">{error}</p>}
  </>;
}
