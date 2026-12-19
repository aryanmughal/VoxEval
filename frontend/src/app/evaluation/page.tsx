"use client"; // Interactive research workspace
import AppHeader from '@/components/layout/AppHeader';
import { useState } from "react";

export default function EvaluationPage() {
  const [question,setQuestion]=useState(""); // Candidate question
  const [answer,setAnswer]=useState(""); // Candidate response
  const [reference,setReference]=useState(""); // Optional trusted evidence
  const [refText,setRefText]=useState("");
  const [hypothesis,setHypothesis]=useState("");
  const [asr,setAsr]=useState(false);
  const [judge,setJudge]=useState(true);
  const [model,setModel]=useState("");
  const [latency,setLatency]=useState("");
  const [tokens,setTokens]=useState("");
  const [duration,setDuration]=useState("");
  const [audio,setAudio]=useState<File|null>(null);
  const [report,setReport]=useState<unknown>(null);
  const [history,setHistory]=useState<{id:string;created_at:string}[]>([]);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const base="/backend-api/api/v1/evaluations"; // Reuse the existing Next.js proxy
  async function request(path:string, init?:RequestInit):Promise<unknown> {
    const response=await fetch(base+path,{...init,cache:"no-store",signal:AbortSignal.timeout(600000)}); // Bound request duration
    if(!response.ok) throw new Error(`HTTP ${response.status}: ${(await response.text()).slice(0,500)}`);
    return response.json();
  }
  async function run(action:()=>Promise<void>) {
    setBusy(true);setError(""); // Prevent overlapping user actions
    try { await action(); } catch(e) {setError(e instanceof Error?e.message:"Request failed");} finally {setBusy(false);}
  }
  const field="w-full rounded border border-border bg-surface p-2";
  const button="rounded border border-border px-4 py-2 disabled:opacity-50";
  return <><AppHeader page="/evaluation" /><main className="vox-lab mx-auto max-w-4xl space-y-5 p-6 text-foreground">

    <h1>Response evaluation</h1>
    <p className="text-muted">Paste a candidate response and optional trusted evidence. Review judge scores alongside the original evidence.</p>
    <form className="space-y-3" onSubmit={e=>{e.preventDefault();void run(async()=>{setReport(null);setReport(await request("",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question,answer,reference:reference.trim()||null,judge,judge_model:model.trim()||null,reference_transcript:asr?refText:null,transcript:asr?hypothesis:null,latency_seconds:latency===""?null:Number(latency),generated_tokens:tokens===""?null:Number(tokens),generation_seconds:duration===""?null:Number(duration)})}));});}}>
      <label className="block">Question<textarea className={field} required maxLength={4000} value={question} onChange={e=>setQuestion(e.target.value)}/></label>
      <label className="block">Candidate answer<textarea className={field} required maxLength={6000} rows={5} value={answer} onChange={e=>setAnswer(e.target.value)}/></label>
      <label className="block">Trusted reference (optional)<textarea className={field} maxLength={6000} value={reference} onChange={e=>setReference(e.target.value)}/></label>
      <label className="block"><input type="checkbox" checked={judge} onChange={e=>setJudge(e.target.checked)}/> Run local LLM judge</label>
      {judge&&<label className="block">Judge model (blank = backend default)<input className={field} maxLength={100} value={model} onChange={e=>setModel(e.target.value)}/></label>}
      <label className="block"><input type="checkbox" checked={asr} onChange={e=>setAsr(e.target.checked)}/> Calculate WER and CER</label>
      {asr&&<><label className="block">Reference transcript<textarea className={field} required maxLength={4000} value={refText} onChange={e=>setRefText(e.target.value)}/></label><label className="block">ASR hypothesis<textarea className={field} maxLength={4000} value={hypothesis} onChange={e=>setHypothesis(e.target.value)}/></label></>}
      <div className="grid gap-2 sm:grid-cols-3"><label>Total latency (s)<input className={field} type="number" min="0" step="any" value={latency} onChange={e=>setLatency(e.target.value)}/></label><label>Generated tokens<input className={field} type="number" min="0" step="1" value={tokens} onChange={e=>setTokens(e.target.value)}/></label><label>Generation time (s)<input className={field} type="number" min="0.000001" step="any" value={duration} onChange={e=>setDuration(e.target.value)}/></label></div>
      <button className={button} disabled={busy}>Run evaluation</button>
    </form>
    <section className="space-y-2 border-t border-border pt-4"><h2 className="font-bold">Acoustic analysis — PCM16 WAV</h2><input type="file" accept=".wav" onChange={e=>setAudio(e.target.files?.[0]??null)}/><button className={button} disabled={busy||!audio} onClick={()=>void run(async()=>{if(!audio)return;const form=new FormData();form.append("file",audio);setReport(null);setReport(await request("/acoustic",{method:"POST",body:form}));})}>Analyze audio</button></section>
    {busy&&<p role="status">Processing… local judge may take several minutes.</p>}{error&&<p role="alert" className="text-danger">{error}</p>}
    {report!==null&&<section className="space-y-2"><h2 className="font-bold">Evaluation report</h2><pre className="overflow-auto whitespace-pre-wrap rounded border border-border p-3 text-xs">{JSON.stringify(report,null,2)}</pre><button className={button} onClick={()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="voxeval-evaluation.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}}>Export JSON</button></section>}
    <button className={button} disabled={busy} onClick={()=>void run(async()=>{const data=await request("");if(!Array.isArray(data))throw new Error("Invalid history");setHistory(data);})}>Load saved reports</button>
    {history.map(item=><button className="block text-primary" key={item.id} disabled={busy} onClick={()=>void run(async()=>setReport(await request("/"+encodeURIComponent(item.id))))}>{item.created_at} — {item.id}</button>)}
  </main></>;
}
