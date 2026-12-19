import asyncio
import math
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.api import drive_routes as routes
from backend.app.main import app
from backend.app.services import drive_service as lab
from backend.app.services.drive_audio import decode, pcm, variants
from backend.app.services.drive_cases import CASES
from scripts.drive_batch import summarize


def run(case, *pairs):
    return asyncio.run(lab.run_pair(case, "rules", list(pairs), {"kind": "manual"}))


def test_all_script_labels_are_consistent():
    assert len(CASES) == 60
    for case in CASES.values():
        assert case["expected"][case["changed"]] != case["before"][case["changed"]]
        assert case["expected"][case["retained"]] == case["before"][case["retained"]]
        first = lab.match_slots(case["domain"], case["initial"], {})
        assert first == case["before"], case["id"]
        assert lab.match_slots(case["domain"], case["followup"], first) == case["expected"], case["id"]
        wrong = lab.match_slots(case["domain"], case["perturbation"], first)
        assert lab.score(case, wrong)["errors"] == [case["changed"]], case["id"]


def test_correct_change_but_lost_constraint():
    case = CASES["navigation-1-english"]
    result = run(case, ("manual", "Actually, Shivajinagar. Allow tolls."))["results"][1]
    assert result["lost"] and result["updated"] and not result["retained"]
    assert result["errors"] == ["tolls"]


def test_empty_speech_is_not_reference():
    case = CASES["calls-2-hindi"]
    result = run(case, ("noisy", ""))["results"][1]
    assert result["no_speech"] and result["metrics"]["wer"] == 1
    assert result["lost"] and result["state"] == case["before"]


def test_whisper_text_reaches_solver_in_shared_history(monkeypatch):
    case = CASES["navigation-1-english"]
    calls = []
    async def fake(client, model, domain, messages):
        calls.append(messages)
        return case["expected"] if messages[-1]["content"] == case["followup"] else case["before"]
    monkeypatch.setattr(lab, "ask", fake)
    result = asyncio.run(lab.run_pair(case, "ollama", [("clean",case["followup"]),("noisy","wrong")], {}))
    assert len(calls) == 3  # identical clean and reference input uses one generation
    assert calls[1][:-1] == calls[2][:-1]
    assert calls[2][-1] == {"role": "user", "content":"wrong"}
    assert result["results"][2]["lost"]


def test_strict_failed_reference_is_not_a_loss(monkeypatch):
    case = CASES["climate-2-hinglish"]
    async def fake(client, model, domain, messages):
        return case["expected"] if messages[-1]["content"] == "recovered" else case["before"]
    monkeypatch.setattr(lab, "ask", fake)
    data = asyncio.run(lab.run_pair(case,"ollama",[("clean","incorrect"),("noisy","recovered")],{}))
    a,b = summarize([data])
    assert a["lost"] == 0 and a["loss_given_reference_pass"] is None
    assert b["recovered"] == 1 and b["change_in_success"] == 1


def test_signal_power_and_reproducibility():
    raw = pcm(21000*np.sin(np.arange(16000)/9))
    for noise in (None, pcm(21000*np.cos(np.arange(8100)/6))):
        a,b,meta = variants(raw, noise, 10)
        assert variants(raw, noise, 10) == (a,b,meta)
        clean, mixed = decode(a),decode(b)
        assert len(clean) == len(mixed) == 16000
        assert 10*math.log10(np.mean(clean**2)/np.mean((mixed-clean)**2)) == pytest.approx(10, abs=.01)


def test_bad_inputs():
    for raw in (b"garbage", pcm(np.zeros(16000)), pcm(np.ones(50))):
        with pytest.raises(ValueError):
            decode(raw)
    with TestClient(app) as client:
        assert client.post("/api/v1/drive/compare", json={"case_id":"bad","transcript":"hi"}).status_code == 404
        assert client.post("/api/v1/drive/speech", data={"case_id":"calls-1-hindi","source":"piper"}).status_code == 422
        assert client.post("/api/v1/drive/speech", data={"case_id":"calls-1-hindi","source":"recording"}).status_code == 422


def test_uploaded_clip_and_noise_are_actually_consumed(monkeypatch):
    from types import SimpleNamespace
    calls = []
    async def transcribe(file, **kwargs):
        calls.append((await file.read(),kwargs["language"]))
        return SimpleNamespace(transcript="Actually, Shivajinagar." if len(calls)==1 else "Mumbai airport")
    monkeypatch.setattr(routes, "transcribe_audio", transcribe)
    monkeypatch.setattr(routes, "store", lambda *args: None)
    wav = pcm(2000*np.sin(np.arange(16000)/20))
    files = {key:("sample.wav",wav,"audio/wav") for key in ("clip","background")}
    with TestClient(app) as client:
        result = client.post("/api/v1/drive/speech", data={"case_id":"navigation-1-english","source":"recording"},files=files)
        assert result.status_code == 200
        assert len(calls) == 2 and calls[0][0] != calls[1][0] and calls[0][1] == "en"
        assert result.json()["source"]["noise"] == "uploaded"
        assert [r["passed"] for r in result.json()["results"]] == [True,True,False]
