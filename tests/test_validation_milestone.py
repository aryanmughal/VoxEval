from backend.app.api.validation_routes import describe, agreement, noisy_wav
import io, wave, struct

def test_statistics():
    assert describe([2])['ci95'] is None  # One observation cannot estimate variance
    assert describe([1,2,3])['mean']==2
    assert describe([1,2,3])['ci95'][0]<2

def test_agreement():
    assert agreement([0,4],[0,4])['weighted_kappa']==1
    assert agreement([2],[2])['weighted_kappa'] is None

def test_noise():
    stream=io.BytesIO()
    with wave.open(stream,'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed')); w.writeframes(struct.pack('<160h',*([1000,-1000]*80)))
    raw=stream.getvalue()
    assert noisy_wav(raw,10)==noisy_wav(raw,10)  # Fixed seed reproducibility
    assert noisy_wav(raw,10)!=raw
