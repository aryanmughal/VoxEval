"""Sequential, persistent benchmark experiments using the existing evaluation rubric."""
import asyncio, json, statistics
from datetime import datetime, timezone
from uuid import uuid4, UUID
import httpx
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field, ConfigDict, model_validator
from backend.app.core.config import settings
from backend.app.db.database import get_db_connection
from backend.app.schemas.evaluation import EvaluationRequest
from backend.app.services.evaluation_service import evaluate

router = APIRouter(prefix='/api/v1/benchmarks', tags=['Research benchmarks'])
lock = asyncio.Lock()  # Serialize benchmark inference within this server process

class Case(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=4000)
    reference: str | None = Field(default=None, min_length=1, max_length=6000)
    language: str = Field(default='en', pattern='^(en|hi|ur|hinglish)$')
    reference_transcript: str | None = Field(default=None, min_length=1, max_length=4000)
    transcript: str | None = Field(default=None, max_length=4000)
    @model_validator(mode='after')
    def paired(self):
        if (self.reference_transcript is None) != (self.transcript is None):
            raise ValueError('Both transcript fields are required together')
        return self

class Dataset(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    cases: list[Case] = Field(min_length=1, max_length=50)

class Run(BaseModel):
    dataset_id: UUID
    models: list[str] = Field(min_length=1, max_length=4)
    judges: list[str] = Field(min_length=1, max_length=4)
    repetitions: int = Field(default=1, ge=1, le=5)
    @model_validator(mode='after')
    def unique(self):
        for names in (self.models, self.judges):
            if len(set(names)) != len(names) or any(not n.strip() or len(n)>100 for n in names):
                raise ValueError('Use distinct nonempty model names')
        return self

def now():
    return datetime.now(timezone.utc).isoformat()  # UTC timestamps for reproducibility

def store(kind, record):
    with get_db_connection() as db:
        db.execute('CREATE TABLE IF NOT EXISTS research_records (kind TEXT, id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        db.execute('INSERT OR REPLACE INTO research_records VALUES (?,?,?)',(kind,record['id'],json.dumps(record,ensure_ascii=False,allow_nan=False)))

def records(kind, identifier=None):
    with get_db_connection() as db:
        db.execute('CREATE TABLE IF NOT EXISTS research_records (kind TEXT, id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        if identifier:
            row=db.execute('SELECT payload FROM research_records WHERE kind=? AND id=?',(kind,str(identifier))).fetchone()
            if not row: raise HTTPException(404,'Record not found')
            return json.loads(row['payload'])
        return [json.loads(r['payload']) for r in db.execute('SELECT payload FROM research_records WHERE kind=? ORDER BY rowid DESC LIMIT 100',(kind,))]

def summarize(values):
    n=len(values)
    return {'n':n,'mean':statistics.mean(values) if n else None,'median':statistics.median(values) if n else None,'sd':statistics.stdev(values) if n>1 else None}  # No fabricated uncertainty for tiny samples

def aggregate(rows):
    groups={}
    for row in rows:
        key=(row['model'],row['judge_model'])
        groups.setdefault(key,[]).append(row)
    result=[]
    for (model,judge), group in groups.items():
        valid=[r for r in group if r.get('scores')]
        metrics={k:summarize([r['scores'][k]['score'] for r in valid if k in r['scores']]) for k in ('relevance','completeness','coherence','correctness','groundedness')}
        result.append({'model':model,'judge':judge,'attempted':len(group),'scored':len(valid),'metrics':metrics,'latency_seconds':summarize([r['latency_seconds'] for r in group if r.get('latency_seconds') is not None])})
    return result

async def execute(record):
    async with lock:
        record['status']='running'; store('run',record)
        try:
            async with httpx.AsyncClient(timeout=settings.ollama_timeout) as client:
                for index,case in enumerate(record['dataset']['cases']):
                    for repetition in range(record['config']['repetitions']):
                        for model in record['config']['models']:
                            answer=None; latency=None; failure=None; raw={}
                            try:
                                import time
                                start=time.perf_counter()  # Measure client-observed inference latency
                                response=await client.post(settings.ollama_base_url.rstrip('/')+'/api/chat',json={'model':model,'stream':False,'messages':[{'role':'user','content':case['question']}],'options':{'temperature':0,'num_predict':256,'num_ctx':4096}})
                                response.raise_for_status(); raw=response.json(); latency=time.perf_counter()-start
                                answer=raw['message']['content']
                                if not isinstance(answer,str) or not answer.strip() or raw.get('done_reason')!='stop': raise ValueError('Incomplete candidate')
                            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                                failure=type(exc).__name__  # Record failed attempts without assigning zero scores
                            for judge in record['config']['judges']:
                                row={'case_index':index,'repetition':repetition+1,'language':case['language'],'model':model,'judge_model':judge,'answer':answer,'latency_seconds':latency,'error':failure,'scores':None}
                                if not failure:
                                    try:
                                        report=await evaluate(EvaluationRequest(question=case['question'],answer=answer,reference=case['reference'],reference_transcript=case['reference_transcript'],transcript=case['transcript'],judge_model=judge,latency_seconds=latency))
                                        row.update(report_id=report['id'],scores=report['judge']['scores'] if report['judge'] else None,error=report['judge_error'],asr=report['asr'],actual_judge=report['judge']['model'] if report['judge'] else None,actual_model=raw.get('model'),generated_tokens=raw.get('eval_count'))
                                    except Exception as exc:
                                        row['error']=type(exc).__name__
                                record['rows'].append(row); store('run',record)  # Persist progress after each judge
            record['status']='completed'
        except Exception as exc:
            record['status']='failed'; record['error']=type(exc).__name__
        finally:
            record['summary']=aggregate(record['rows']); record['finished_at']=now(); store('run',record)

@router.post('/datasets',status_code=201)
def create_dataset(dataset: Dataset):
    record={'id':str(uuid4()),'created_at':now(),**dataset.model_dump()}; store('dataset',record); return record

@router.get('/datasets')
def datasets(): return records('dataset')

@router.post('/runs',status_code=202)
async def start_run(request: Run, tasks: BackgroundTasks):
    dataset=records('dataset',request.dataset_id)
    count=len(dataset['cases'])*len(request.models)*len(request.judges)*request.repetitions
    if count>100: raise HTTPException(422,'Maximum 100 judge attempts per run')
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            response=await client.get(settings.ollama_base_url.rstrip('/')+'/api/tags'); response.raise_for_status()
            installed={m['name']:m.get('digest') for m in response.json()['models']}
        except (httpx.HTTPError,ValueError,KeyError): raise HTTPException(503,'Cannot list installed models')
    if not set(request.models+request.judges)<=installed.keys(): raise HTTPException(422,'Use exact installed Ollama model names')
    record={'id':str(uuid4()),'created_at':now(),'status':'queued','dataset':dataset,'config':request.model_dump(mode='json'),'model_digests':{m:installed[m] for m in request.models+request.judges},'expected_rows':count,'rows':[],'summary':[],'protocol':{'candidate_temperature':0,'candidate_context':4096,'candidate_max_tokens':256,'judge_rubric':'voxeval-1.0','order':'case, repetition, candidate, judge; not randomized'}}
    store('run',record); tasks.add_task(execute,record); return record

@router.get('/runs')
def runs(): return [{k:r[k] for k in ('id','created_at','status','expected_rows')} for r in records('run')]

@router.get('/runs/{identifier}')
def detail(identifier: UUID): return records('run',identifier)
