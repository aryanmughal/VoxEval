"use client";

import { useEffect, useState } from "react";
import { ArrowRight, AudioLines, BookOpen, Check, ChevronRight, Download, History, LoaderCircle, MapPin, Play, RotateCcw, SlidersHorizontal, X } from "lucide-react";
import AppHeader from "@/components/layout/AppHeader";
import Recorder from "./recorder";
import "./drive.css";

type State = Record<string,string | null>;
type Scenario = { id:string; family:string; domain:string; language:string; initial:string; followup:string; perturbation:string; before:State; expected:State; changed:string; retained:string };
type Catalog = { cases:Scenario[]; models:string[]; default_model:string; whisper:string };
type Result = { condition:string; text:string; state:State; passed:boolean; errors:string[]; lost:boolean; recovered:boolean; metrics:{wer:number;word_edits:number;reference_words:number} };
type Entry = { id:string; created_at:string; case:Scenario; model:string; source:{kind:string;noise?:string;snr_db?:number;recognizer?:string} };
type Run = Entry & { results:Result[]; initial_state:State; initial_ok:boolean; inference_seconds:number };
type Mode = "manual" | "piper" | "recording";
const api = "/backend-api/api/v1/drive";
const labels: Record<string,string> = {reference:"Reference",clean:"Clean speech",noisy:"Noisy speech",manual:"Edited text"};
const modes: [Mode,string][] = [["manual","Edit text"],["piper","Piper voice"],["recording","My audio"]];
const describe = (s:State) => Object.entries(s).map(([k,v]) => k + " = " + (v ?? "unknown")).join("  ·  ");
const message = (e:unknown) => e instanceof Error ? e.message : "Something went wrong. Check your local API.";
async function query<T>(path:string, options?:RequestInit):Promise<T> {
  const response = await fetch(api+path, { cache:"no-store", ...options });
  const data = await response.json().catch(()=>null);
  if (!response.ok || !data) throw new Error(typeof data?.detail === "string" ? data.detail : "Drive Lab could not reach its API. Start the research launcher and retry.");
  return data;
}

function exportRun(run:Run) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(run,null,2)], {type:"application/json"}));
  const a = document.createElement("a");
  a.href=url; a.download=run.case.id+"-"+run.id.slice(0,8)+".json"; a.click();
  setTimeout(()=>URL.revokeObjectURL(url), 1000);
}

function Results({ run }: {run:Run}) {
  const c = run.case;
  const reference = run.results[0];
  const variants = run.results.slice(1);
  const manual = run.source.kind === "manual";
  const teach = !reference.passed ? "The reference also failed. Fix or investigate this baseline before blaming speech recognition."
    : variants.some(v=>v.lost) ? (manual ? "The edited input changed a successful task into a failure. This is a controlled text test." : "At least one speech transcript turned a successful reference into a failed task. Inspect the changed field below.")
    : variants.some(v=>v.metrics.word_edits) ? "The wording changed, but the task still passed. Word errors and action errors measure different things."
    : "All inputs led to the expected action. Try a more challenging correction or a lower signal-to-noise ratio.";
  return <>
    <div className="dl-between"><h2>Run comparison</h2><button className="dl-quiet" onClick={()=>exportRun(run)}><Download size={15}/> JSON</button></div>
    <p className="dl-meta">{c.family} · {c.language} · {run.model} · {manual ? "Controlled text" : (run.source.kind==="piper"?"Synthetic voice":"Recording")+" · Whisper "+run.source.recognizer+" · "+run.source.noise+" · "+run.source.snr_db+" dB"}</p>
    <div className="dl-first">First turn · {run.initial_ok?"Correct":"Incorrect"}<strong>{describe(run.initial_state)}</strong></div>
    {run.results.map(r=><article className="dl-result" key={r.condition}>
      <div className="dl-between"><h3>{labels[r.condition]}</h3><span className={r.passed?"dl-pass":"dl-fail"}>{r.passed?<Check size={14}/>:<X size={14}/>}{r.passed?"Pass":"Fail"}</span></div>
      <p>{r.text || "No speech detected"}</p>
      <div className="dl-chips">{Object.keys(c.expected).map(key=><span key={key} className={r.errors.includes(key)?"dl-wrong":""}>{key} · {r.state[key] || "unknown"}{r.errors.includes(key) && " (expected "+c.expected[key]+")"}</span>)}</div>
      {r.condition!=="reference" && <small>{manual ? "Text difference" : "Word error rate"} {Math.round(r.metrics.wer * 1000)/10}% · {r.metrics.word_edits} edits / {r.metrics.reference_words} words</small>}
    </article>)}
    <div className="dl-tip"><strong>How to read this</strong><p>{teach}</p></div>
    <details><summary>Inspect both instructions</summary><p>{c.initial}</p><p>{c.followup}</p><p>Expected final state · {describe(c.expected)}</p></details>
  </>;
}

function Lesson({ scenario:c }: {scenario:Scenario}) {
  return <>
    <div className="dl-between"><h2>What counts as a pass?</h2><BookOpen size={21}/></div>
    <p className="dl-meta">The simulator checks two fields after the correction.</p>
    <div className="dl-map">
      <span className="dl-step"><MapPin size={18}/> Expected state</span>
      {[c.changed,c.retained].map(k=><div key={k} className="dl-route">
        <div><small>{k===c.changed?"Change":"Keep"} · {k}</small><b>{c.before[k]}</b></div>
        <ArrowRight size={20}/><strong>{c.expected[k]}</strong>
      </div>)}
    </div>
    <div className="dl-how">
      <h3>How the test works</h3>
      {[
        ["Start one conversation","The assistant processes the first request. Both trials inherit its actual response."],
        ["Change only the follow-up","Compare the correct sentence with an edit, or use Whisper on clean and noisy audio."],
        ["Check what the assistant did","A rule checks both values against the target. One wrong field fails the task."],
      ].map(([title,body],i)=><div key={title}><span>{i+1}</span><div><strong>{title}</strong><p>{body}</p></div></div>)}
    </div>
    <div className="dl-tip">Try the same text twice, then change one word. Predict which field will fail before you run it.</div>
  </>;
}

function Experiment({ catalog, c, choose }: { catalog:Catalog;c:Scenario;choose:(id:string)=>void }) {
  const [mode,setMode] = useState<Mode>("manual");
  const [model,setModel] = useState("rules");
  const [text,setText] = useState(c.perturbation);
  const [clip,setClip] = useState<File|null>(null);
  const [noise,setNoise] = useState<File|null>(null);
  const [snr,setSnr] = useState(10);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const [result,setResult] = useState<Run|null>(null);
  const [history,setHistory] = useState<Entry[]|null>(null);
  const [input,setInput] = useState<"mic"|"file">("mic");
  useEffect(()=>{
    if (!busy && (result || history) && window.matchMedia("(max-width:840px)").matches) {
      document.querySelector(".dl-output")?.scrollIntoView({ block:"start" });
    }
  },[busy,result,history]);
  const cases = catalog.cases.filter(x=>x.language===c.language);
  const domains = Array.from(new Set(cases.map(x=>x.domain)));
  function reset() {setResult(null); setHistory(null); setError("");}
  async function submit() {
    reset(); setBusy(true);
    const data = {case_id:c.id, engine:model==="rules"?"rules":"ollama", ...(model==="rules"?{}:{model})};
    try {
      if (mode==="manual") {
        setResult(await query<Run>("/compare",{method:"POST", headers:{"Content-Type":"application/json"},body:JSON.stringify({...data,transcript:text})}));
      } else {
        const form = new FormData();
        Object.entries(data).forEach(([k,v])=>form.append(k,v));
        form.append("source",mode); form.append("snr",String(snr));
        if(mode==="recording" && clip) form.append("clip",clip);
        if(noise) form.append("background",noise);
        setResult(await query<Run>("/speech",{method:"POST",body:form}));
      }
    } catch(e){setError(message(e));} finally {setBusy(false);}
  }
  async function openHistory(id?:string) {
    setBusy(true); setError("");
    try {
      if(id) {setResult(await query<Run>("/runs/"+id)); setHistory(null);}
      else {setHistory(await query<Entry[]>("/runs"));}
    } catch(e){setError(message(e));} finally {setBusy(false);}
  }
  return <>
    <div className="dl-heading">
      <div><span className="dl-eyebrow"><AudioLines size={16}/> VoxEval Research</span>
        <h1>Drive Lab</h1>
        <p>Can a voice assistant follow a correction without forgetting the first request?</p>
      </div>
      <div className="dl-inline">
        <a className="dl-history" href="/drive-pilot.html" target="_blank" rel="noreferrer"><BookOpen size={17}/> Pilot results</a>
        <button type="button" className="dl-history" onClick={()=>history ? setHistory(null) : openHistory()} disabled={busy}><History size={17}/>{history?"Close history":"Run history"}</button>
      </div>
    </div>
    <div className="dl-grid">
      <section className="dl-panel">
        <div className="dl-between"><h2>Set up a test</h2><span className="dl-count">{cases.length} scenarios</span></div>
        <fieldset disabled={busy} onChange={()=>reset()}>
          <div className="dl-fields">
            <label>Scenario<select value={c.id} onChange={e=>choose(e.target.value)}>
              {domains.map(d=><optgroup key={d} label={d}>{cases.filter(x=>x.domain===d).map(s=><option value={s.id} key={s.id}>{s.domain} {s.family.split("-")[1]} · {s.changed}</option>)}</optgroup>)}
            </select></label>
            <label>Language<select value={c.language} onChange={e=>choose(c.family+"-"+e.target.value.toLowerCase())}>{catalog.cases.filter(x=>x.family===c.family).map(x=><option key={x.id}>{x.language}</option>)}</select></label>
          </div>
          <div className="dl-script">
            <div><span>01</span><p>{c.initial}</p></div>
            <div><span>02</span><p>{c.followup}</p></div>
          </div>
          <label>Assistant<select value={model} onChange={e=>setModel(e.target.value)}>
            <option value="rules">Rules · literal match</option>{catalog.models.map(name=><option key={name} value={name}>{name} · Ollama</option>)}
          </select></label>
          {!catalog.models.length && <p className="dl-meta">Start Ollama and reload to test a local LLM.</p>}
          <div className="dl-switch">{modes.map(([id,name])=><button type="button" key={id} disabled={id==="piper" && c.language!=="English"} title={id==="piper"?"English voice only":undefined} aria-pressed={mode===id} onClick={()=>{reset();setMode(id);setClip(null);setNoise(null);}}>{name}</button>)}</div>
          {mode==="manual" ? <>
            <label>What the assistant heard<textarea maxLength={600} value={text} onChange={e=>setText(e.target.value)} rows={2}/></label>
            <div className="dl-inline"><button type="button" onClick={()=>{reset();setText(c.followup);}}>Copy original</button><button type="button" onClick={()=>{reset();setText(c.perturbation);}}>Insert an error</button></div>
          </> : <>
            {mode==="recording" && <>
              <p className="dl-meta">Record only line 02, exactly as written. Use your own voice or a consenting speaker.</p>
              <div className="dl-inline">
                <button type="button" aria-pressed={input==="mic"} onClick={()=>{setInput("mic"); setClip(null);reset();}}>Microphone</button>
                <button type="button" aria-pressed={input==="file"} onClick={()=>{setInput("file");setClip(null);reset();}}>WAV upload</button>
              </div>
              {input==="mic"?<Recorder onClip={f=>{reset();setClip(f);}}/>:<label>Speech WAV<input type="file" accept=".wav" onChange={e=>setClip(e.target.files?.[0]??null)}/></label>}
              {clip && <small>Ready · {clip.name}</small>}
            </>}
            {mode==="piper" && <p className="dl-meta">Piper reads line 02. Whisper transcribes two copies, one with added noise. This is synthetic English speech.</p>}
            <label>Signal-to-noise ratio · {snr} dB<input type="range" min="0" max="30" step="5" value={snr} onChange={e=>setSnr(Number(e.target.value))}/></label>
            <small>Lower values add more noise. Default noise is computer generated.</small>
            <details><summary>Use a real background sound{noise?" · Selected":""}</summary><label>Optional road or cabin WAV<input type="file" accept=".wav" onChange={e=>setNoise(e.target.files?.[0]??null)}/></label><small>16-bit PCM WAV · 0.25–25 seconds · 6 MiB max</small></details>
          </>}
          <button type="button" className="dl-go" disabled={busy || (mode==="recording" && !clip)} onClick={submit}>{busy?<><LoaderCircle className="dl-spin" size={18}/> Working…</>:<><Play size={16} fill="currentColor"/>Run comparison</>}</button>
          <small>Saved locally with transcripts and results. Raw clips are discarded.</small>
        </fieldset>
        {error && <p role="alert">{error}</p>}
      </section>
      <section className="dl-panel dl-output" aria-live="polite">
        {busy ? <div className="dl-busy"><LoaderCircle size={31} className="dl-spin"/><h2>Processing locally</h2><p>The first run can take a minute while models load.</p></div> :
          history ? <><div className="dl-between"><h2>Recent runs</h2><button className="dl-quiet" onClick={()=>setHistory(null)}>Close</button></div>
          {!history.length && <p>No saved runs yet.</p>}
          {history.map(h=><button key={h.id} className="dl-entry" onClick={()=>openHistory(h.id)}><span><b>{h.case.family} · {h.case.language}</b><small>{h.model} · {h.source.kind} · {new Date(h.created_at).toLocaleString()}</small></span><ChevronRight size={16}/></button>)}</>
          : result ? <><Results run={result}/><button className="dl-quiet" type="button" onClick={reset}><RotateCcw size={15}/> Back to explanation</button></> : <Lesson scenario={c}/>}
      </section>
    </div>
    <p className="dl-foot"><SlidersHorizontal size={16}/> Closed simulator · 5 domains · 3 language variants · No connection to a vehicle</p>
  </>;
}

export default function Drive() {
  const [catalog,setCatalog]=useState<Catalog|null>(null);
  const [id,setId]=useState("navigation-1-english");
  const [error,setError]=useState("");
  useEffect(()=>{let alive=true;
    query<Catalog>("/cases").then(data=>{if(alive)setCatalog(data);}).catch(e=>{if(alive)setError(message(e));});
    return ()=>{alive=false;};
  },[]);
  const c=catalog?.cases.find(x=>x.id===id);
  return <><AppHeader page="/drive"/><main className="dl">
    {error ? <p role="alert">{error}</p> : catalog && c ? <Experiment key={id} catalog={catalog} c={c} choose={setId}/> : <p role="status">Loading driving scenarios…</p>}
  </main></>;
}
