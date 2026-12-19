import wave, struct
import pytest
from backend.app.services.evaluation_service import asr_metrics, acoustic_metrics

def test_asr():
    result=asr_metrics('hello world','hello word')  # One word substitution and one character deletion
    assert result['wer']==.5
    assert result['cer']==pytest.approx(1/11)
    assert asr_metrics('hello','')['wer']==1
    assert asr_metrics('HELLO','hello')['cer']==0

def test_audio(tmp_path):
    path=tmp_path/'silence.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed'))
        f.writeframes(struct.pack('<h',0)*16000)  # One second of digital silence
    result=acoustic_metrics(path)
    assert result['duration_seconds']==1
    assert result['rms']==0 and result['rms_dbfs'] is None
    assert result['quiet_fraction']==1 and result['clipping_fraction']==0
