from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
import wave
from fastapi import APIRouter, Form, HTTPException, UploadFile, File
from starlette.concurrency import run_in_threadpool
from backend.app.schemas.evaluation import EvaluationRequest
from backend.app.services.evaluation_service import evaluate, acoustic_metrics, read_reports, save_report
from datetime import datetime, timezone
from uuid import uuid4

router = APIRouter(prefix='/api/v1/evaluations', tags=['Evaluation'])  # Independent research endpoints

@router.post('', status_code=201)
async def create(request: EvaluationRequest):
    return await evaluate(request)  # Evaluate and persist the report

@router.get('')
def listing():
    return read_reports()  # Latest 100 report identifiers

@router.get('/{report_id}')
def detail(report_id: UUID):
    result = read_reports(str(report_id))
    if result is None: raise HTTPException(404,'Report not found')
    return result

@router.post('/acoustic', status_code=201)
async def acoustic(file: UploadFile = File(...), transcript: str | None = Form(None, max_length=4000)):
    """Signal and speech descriptors. Optional transcript enables words-per-minute over voiced time."""
    try:
        with TemporaryDirectory() as directory:
            path=Path(directory)/'input.wav'  # Never trust client filenames as paths
            size=0
            with path.open('wb') as output:
                while chunk := await file.read(1024*1024):
                    size+=len(chunk)
                    if size>25*1024*1024: raise HTTPException(413,'Maximum upload is 25 MiB')
                    output.write(chunk)
            try: metrics=await run_in_threadpool(acoustic_metrics,path,transcript)
            except (ValueError,wave.Error,EOFError,ZeroDivisionError): raise HTTPException(422,'Require valid PCM16 WAV up to 300 seconds')
        report={'id':str(uuid4()),'created_at':datetime.now(timezone.utc).isoformat(),'acoustic':metrics,'filename':file.filename}
        await run_in_threadpool(save_report,report)  # Store measurements, not uploaded audio
        return report
    finally: await file.close()
