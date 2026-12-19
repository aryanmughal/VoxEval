"use client"; // Interactive research laboratory
import AppHeader from '@/components/layout/AppHeader';
import { useState } from "react";

type Dataset = {id:string;name:string};
type Run = {id:string;status:string;expected_rows:number;rows:Record<string,unknown>[];summary:{model:string;judge:string;attempted:number;scored:number;metrics:Record<string,{mean:number|null;n:number}>}[]};
const sample = JSON.stringify([{question:"What is machine learning?",reference:"Machine learning learns patterns from data.",language:"en"},{question:"मशीन लर्निंग क्या है?",reference:"मशीन लर्निंग डेटा से पैटर्न सीखती है।",language:"hi"}],null,2);
const base="/backend-api/api/v1/benchmarks";
async function api<T>(path:string,body?:unknown):Promise<T>{
  const response=await fetch(base+path,{cache:"no-store",...(body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})}); // Use existing same-origin proxy
  if(!response.ok) throw new Error(`HTTP ${response.status}: ${(await response.text()).slice(0,500)}`);
  return response.json() as Promise<T>;
}
function download(name:string,content:string,type:string){
  const url=URL.createObjectURL(new Blob([content],{type})); // Export locally without another request
  const anchor=document.createElement("a");anchor.href=url;anchor.download=name;anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function csvCell(value:unknown){
  let text=typeof value==="object"?JSON.stringify(value):String(value??"");
  if(/^[\s]*[=+@-]/.test(text))text="'"+text; // Prevent spreadsheet formula injection
  return '"'+text.replaceAll('"','""')+'"';
}
export default function Benchmarks(){
  const [name,setName]=useState("Pilot dataset"),[source,setSource]=useState(sample),[datasets,setDatasets]=useState<Dataset[]>([]),[dataset,setDataset]=useState("");
  const [models,setModels]=useState("qwen2.5:3b"),[judges,setJudges]=useState("qwen2.5:3b"),[reps,setReps]=useState(1);
  const [run,setRun]=useState<Run|null>(null),[runId,setRunId]=useState(""),[history,setHistory]=useState<{id:string;status:string}[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState("");
  async function action(fn:()=>Promise<void>){setBusy(true);setError("");try{await fn();}catch(e){setError(e instanceof Error?e.message:"Request failed");}finally{setBusy(false);}}
  const field="w-full rounded border border-border bg-surface p-2",button="rounded border border-border px-4 py-2 disabled:opacity-50";
  return <><AppHeader page="/benchmarks" /><main className="vox-lab mx-auto max-w-5xl space-y-5 p-6 text-foreground">

    <h1>Benchmarks</h1>
    <p>Sequential model comparisons. Judge scores are exploratory. Use exact installed model names.</p>
    <section className="space-y-2"><h2 className="font-bold">1. Dataset</h2><input aria-label="Dataset name" className={field} value={name} onChange={e=>setName(e.target.value)}/><textarea aria-label="Dataset JSON" className={field} rows={12} value={source} onChange={e=>setSource(e.target.value)}/>
    <input aria-label="Import JSON dataset" type="file" accept=".json" onChange={e=>{const file=e.target.files?.[0];if(file)void action(async()=>{if(file.size>1000000)throw new Error("Dataset exceeds 1 MB");setSource(await file.text());});}}/>
    <div className="flex gap-2"><button className={button} disabled={busy} onClick={()=>void action(async()=>{const d=await api<Dataset>("/datasets",{name,cases:JSON.parse(source)});setDataset(d.id);setDatasets(await api<Dataset[]>("/datasets"));})}>Save dataset</button><button className={button} disabled={busy} onClick={()=>void action(async()=>setDatasets(await api<Dataset[]>("/datasets")))}>Load datasets</button></div>
    <select aria-label="Saved dataset" className={field} value={dataset} onChange={e=>setDataset(e.target.value)}><option value="">Select dataset</option>{datasets.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></section>
    <section className="space-y-2"><h2 className="font-bold">2. Experiment</h2><label>Candidate models (comma separated)<input className={field} value={models} onChange={e=>setModels(e.target.value)}/></label><label>Judge models (comma separated)<input className={field} value={judges} onChange={e=>setJudges(e.target.value)}/></label><label>Repetitions<input className={field} type="number" min={1} max={5} value={reps} onChange={e=>setReps(Number(e.target.value))}/></label>
    <button className={button} disabled={busy||!dataset} onClick={()=>void action(async()=>{const r=await api<Run>("/runs",{dataset_id:dataset,models:models.split(",").map(s=>s.trim()),judges:judges.split(",").map(s=>s.trim()),repetitions:reps});setRun(r);setRunId(r.id);})}>Start benchmark</button></section>
    <section className="space-y-2"><h2 className="font-bold">3. Results</h2><button className={button} disabled={busy} onClick={()=>void action(async()=>setHistory(await api("/runs")))}>Load previous runs</button><select aria-label="Previous runs" className={field} value={runId} onChange={e=>setRunId(e.target.value)}><option value={runId}>{runId||"Select run"}</option>{history.filter(r=>r.id!==runId).map(r=><option key={r.id} value={r.id}>{r.id} — {r.status}</option>)}</select><button className={button} disabled={busy||!runId} onClick={()=>void action(async()=>setRun(await api<Run>(`/runs/${runId}`)))}>Refresh progress</button>
    {run&&<><p role="status">{run.status}: {run.rows.length}/{run.expected_rows} judge attempts</p>{run.summary.map(g=><div key={g.model+"/"+g.judge} className="rounded border border-border p-3"><h3>{g.model} / {g.judge} — {g.scored}/{g.attempted} scored</h3>{Object.entries(g.metrics).map(([k,v])=><div key={k} className="my-2"><span>{k}: {v.mean?.toFixed(2)??"N/A"} (n={v.n})</span><div className="h-2 bg-surface"><div className="h-2 bg-cyan-500" style={{width:`${(v.mean??0)*25}%`}}/></div></div>)}</div>)}<div className="flex flex-wrap gap-2"><button className={button} onClick={()=>download(`${run.id}.json`,JSON.stringify(run,null,2),"application/json")}>JSON</button><button className={button} onClick={()=>{const keys=Array.from(new Set(run.rows.flatMap(r=>Object.keys(r))));download(`${run.id}.csv`,[keys.map(csvCell).join(","),...run.rows.map(r=>keys.map(k=>csvCell(r[k])).join(","))].join("\r\n"),"text/csv;charset=utf-8");}}>CSV</button><button className={button} onClick={()=>{const escaped=JSON.stringify(run,null,2).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");download(`${run.id}.html`,`<!doctype html><meta charset="utf-8"><title>VoxEval report</title><h1>VoxEval research report</h1><pre>${escaped}</pre>`,"text/html");}}>HTML</button></div></>}
    </section>{error&&<p role="alert" className="text-danger">{error}</p>}
  </main></>;
}
