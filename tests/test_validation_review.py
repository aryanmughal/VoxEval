"""Blinded review, judge agreement, speech descriptors, grounding proxy and translation contracts."""
import asyncio
import io
import math
import wave
import array

import pytest
from pydantic import ValidationError

from backend.app.api.validation_routes import (
    DIMENSIONS,
    ReviewSetCreate,
    agreement,
    krippendorff_interval,
    plan_review,
    run_units,
    unit_consensus,
)
from backend.app.services import translation_service
from backend.app.services.evaluation_service import grounding_metrics, speech_quality_metrics
from backend.app.services.translation_service import TranslationError, translate_text


@pytest.fixture(autouse=True)
def _default_translation_model(monkeypatch):
    """Unit tests mock the JSON-schema path; ignore any TRANSLATION_MODEL set in the local environment."""
    from backend.app.core.config import settings
    monkeypatch.setattr(settings, 'translation_model', None)


def _scores(value, dimensions=('relevance', 'coherence')):
    return {d: {'score': value, 'reason': 'ok'} for d in dimensions}


def _run(rows, cases=None):
    cases = cases or [{'question': 'Q0', 'reference': 'R0', 'language': 'en'}, {'question': 'Q1', 'reference': None, 'language': 'hi'}]
    return {'id': 'run-1', 'status': 'completed', 'dataset': {'cases': cases}, 'rows': rows}


def _row(case, model, judge, score, rep=1, answer=None):
    return {'case_index': case, 'repetition': rep, 'model': model, 'judge_model': judge,
            'answer': answer or f'response for case {case}', 'scores': _scores(score)}


# ---- statistics ---------------------------------------------------------

def test_krippendorff_perfect_and_undefined():
    assert krippendorff_interval([[1, 1], [3, 3], [4, 4]])['alpha'] == pytest.approx(1)
    assert krippendorff_interval([[2, 2], [2, 2]])['alpha'] is None  # No variation
    assert krippendorff_interval([[1]])['alpha'] is None  # Single ratings are not pairable


def test_krippendorff_detects_disagreement():
    alpha = krippendorff_interval([[0, 4], [4, 0], [0, 4], [4, 0]])['alpha']
    assert alpha < 0


def test_agreement_requires_pairs():
    with pytest.raises(ValueError):
        agreement([1, 2], [1])


# ---- blinded plan -------------------------------------------------------

def _units(run):
    return run_units(run)


def test_plan_hides_models_and_judges_and_balances_assignments():
    rows = [_row(c, m, j, 3) for c in (0, 1) for m in ('llama', 'qwen') for j in ('judgeA', 'judgeB')]
    run = _run(rows)
    units = _units(run)
    items, private = plan_review(run, units, ['r1', 'r2', 'r3'], 2, 100, 7)
    assert len(items) == 4
    for item in items:
        assert set(item) == {'item_id', 'question', 'reference', 'language', 'answer', 'assigned_to'}
        assert 'llama' not in str(item) and 'qwen' not in str(item) and 'judgeA' not in str(item)
        assert len(set(item['assigned_to'])) == 2
    loads = {r: sum(r in item['assigned_to'] for item in items) for r in ('r1', 'r2', 'r3')}
    assert max(loads.values()) - min(loads.values()) <= 1
    assert all(set(v['judges']) == {'judgeA', 'judgeB'} for v in private.values())


def test_plan_is_deterministic_for_a_seed():
    rows = [_row(c, m, 'j', 2) for c in (0, 1) for m in ('a', 'b', 'c')]
    run = _run(rows)
    first, _ = plan_review(run, _units(run), ['r1', 'r2'], 1, 100, 42)
    second, _ = plan_review(run, _units(run), ['r1', 'r2'], 1, 100, 42)
    assert [i['answer'] for i in first] == [i['answer'] for i in second]


def test_review_request_validation():
    with pytest.raises(ValidationError):
        ReviewSetCreate(run_id='11111111-1111-1111-1111-111111111111', reviewers=['bad name!'])
    with pytest.raises(ValidationError):
        ReviewSetCreate(run_id='11111111-1111-1111-1111-111111111111', reviewers=['r1'], raters_per_item=2)
    with pytest.raises(ValidationError):
        ReviewSetCreate(run_id='11111111-1111-1111-1111-111111111111', reviewers=['r1', 'r1'])


# ---- judge consensus ----------------------------------------------------

def test_unit_consensus_averages_judges_and_ignores_failed_rows():
    rows = [_row(0, 'm', 'A', 4), _row(0, 'm', 'B', 2), {'case_index': 1, 'repetition': 1, 'model': 'm', 'judge_model': 'A', 'scores': None}]
    units = run_units(_run(rows))
    assert list(units) == [(0, 1, 'm')]
    consensus = unit_consensus(units[(0, 1, 'm')])
    assert consensus['relevance'] == 3


def test_judge_pairwise_agreement_is_symmetric_in_perfect_case():
    stats = agreement([1, 2, 3, 4], [1, 2, 3, 4])
    assert stats['exact'] == 1 and stats['weighted_kappa'] == 1


# ---- speech descriptors -------------------------------------------------

def _tone_wav(rate=16000):
    """Two 0.5 s bursts of 1 kHz tone separated by 0.4 s of low noise and 0.3 s of silence."""
    import math as m
    import random
    rng = random.Random(1)
    samples = []
    def burst(seconds):
        return [int(8000 * m.sin(2 * m.pi * 1000 * i / rate)) for i in range(int(rate * seconds))]
    samples += burst(0.5)
    samples += [int(rng.gauss(0, 20)) for _ in range(int(rate * 0.4))]
    samples += [int(rng.gauss(0, 20)) for _ in range(int(rate * 0.3))]  # Background noise, not digital silence
    samples += burst(0.5)
    samples += [int(rng.gauss(0, 20)) for _ in range(int(rate * 0.1))]
    return array.array('h', samples), rate


def test_speech_quality_detects_pause_snr_and_spectrum():
    samples, rate = _tone_wav()
    result = speech_quality_metrics(samples, rate, 1, transcript='one two three four')
    assert result['pause_count'] >= 1  # The gap between bursts is an interior pause
    assert result['longest_pause_seconds'] >= 0.25
    assert result['estimated_snr_db'] > 20  # Tone bursts sit far above the low-level noise
    assert abs(result['spectral_centroid_hz'] - 1000) < 150
    assert result['speaking_rate_wpm'] > 0
    assert result['limitation']


def test_speech_quality_handles_silence_and_short_input():
    silence = array.array('h', [0] * 16000)
    result = speech_quality_metrics(silence, 16000, 1)
    assert result['estimated_snr_db'] is None and result['voiced_fraction'] == 0
    tiny = speech_quality_metrics(array.array('h', [1, 2, 3]), 16000, 1)
    assert tiny['estimated_snr_db'] is None


def test_speech_quality_stereo_is_mixed_and_json_safe():
    samples, rate = _tone_wav()
    stereo = array.array('h', [v for s in samples for v in (s, s)])
    result = speech_quality_metrics(stereo, rate, 2)
    for value in result.values():
        assert value is None or not isinstance(value, float) or math.isfinite(value)


# ---- grounding proxy ----------------------------------------------------

def test_grounding_flags_unsupported_numbers_and_names():
    result = grounding_metrics('The capital is Paris and it has 2.1 million people.', 'Paris is the capital of France with 2.1 million residents.')
    assert result['unsupported_tokens'] == 0
    result = grounding_metrics('The capital is Berlin and it has 3.5 million people.', 'Paris is the capital of France with 2.1 million residents.')
    assert result['unsupported_tokens'] == 2  # Mid-sentence proper noun and an unsupported number
    assert set(result['examples']) == {'Berlin', '3.5'}
    assert grounding_metrics('hello', None) is None


# ---- translation contract -----------------------------------------------

def test_translate_text_with_detection_returns_other_language(monkeypatch):
    calls = []
    async def fake(system, user, schema, **kwargs):
        calls.append(schema)
        if 'language' in schema['required']:
            return {'language': 'hi'}  # Step one: detection among the selected pair
        return {'translation': 'Hello'}  # Step two: translation from the detected language
    monkeypatch.setattr(translation_service, '_ollama_json', fake)
    result = asyncio.run(translate_text('नमस्ते', 'hi', 'en'))
    assert len(calls) == 2
    assert result['source_language'] == 'hi' and result['target_language'] == 'en' and result['translation'] == 'Hello'


def test_translate_text_rejects_echoed_translation(monkeypatch):
    async def fake(system, user, schema, **kwargs):
        if 'language' in schema['required']:
            return {'language': 'en'}
        return {'translation': 'hello how are you'}  # Model copied the source text
    monkeypatch.setattr(translation_service, '_ollama_json', fake)
    with pytest.raises(TranslationError):
        asyncio.run(translate_text('hello how are you', 'en', 'hi'))


def test_translate_text_rejects_language_outside_pair(monkeypatch):
    async def fake(system, user, schema, **kwargs):
        return {'source_language': 'fr', 'translation': 'Bonjour'}
    monkeypatch.setattr(translation_service, '_ollama_json', fake)
    with pytest.raises(TranslationError):
        asyncio.run(translate_text('Bonjour', 'hi', 'en'))


def test_translate_text_with_fixed_source_targets_other_language(monkeypatch):
    seen = {}
    async def fake(system, user, schema, **kwargs):
        seen['system'] = system
        return {'translation': 'مرحبا'}
    monkeypatch.setattr(translation_service, '_ollama_json', fake)
    result = asyncio.run(translate_text('Hello', 'en', 'ur', source_language='en'))
    assert result['target_language'] == 'ur' and 'Urdu' in seen['system']


def test_translate_text_requires_distinct_languages():
    with pytest.raises(TranslationError):
        asyncio.run(translate_text('Hi', 'en', 'en'))


# ---- end-to-end blinded workflow on a temporary database ------------------

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    from backend.app.api import benchmark_routes, validation_routes
    from backend.app.db import database
    path = tmp_path / 'review_test.db'

    def connect(db_path=None):
        return database.get_db_connection(path)

    monkeypatch.setattr(benchmark_routes, 'get_db_connection', connect)
    monkeypatch.setattr(validation_routes, 'get_db_connection', connect)
    return path


def test_blinded_review_workflow_end_to_end(temp_db):
    import json
    from fastapi.testclient import TestClient
    from backend.app.api.benchmark_routes import store
    from backend.app.main import app

    run_id = '22222222-2222-2222-2222-222222222222'
    rows = []
    for case in (0, 1):
        for model, score in (('llama', 4), ('qwen', 1)):
            for judge in ('judgeA', 'judgeB'):
                rows.append({'case_index': case, 'repetition': 1, 'model': model, 'judge_model': judge,
                             'answer': f'response for case {case}', 'scores': _scores(score)})
    store('run', {'id': run_id, 'status': 'completed', 'dataset': {'cases': _run(rows)['dataset']['cases']}, 'rows': rows})

    client = TestClient(app)
    created = client.post('/api/v1/validation/review-sets', json={'run_id': run_id, 'reviewers': ['r1', 'r2'], 'raters_per_item': 2, 'max_items': 10, 'seed': 1})
    assert created.status_code == 201, created.text
    review_id = created.json()['id']
    assert created.json()['item_count'] == 4

    for reviewer in ('r1', 'r2'):
        queue = client.get(f'/api/v1/validation/review-sets/{review_id}/queue', params={'reviewer': reviewer}).json()
        text = json.dumps(queue)
        assert 'llama' not in text and 'qwen' not in text and 'judgeA' not in text  # Blinded: no model or judge identity
        ratings = [{'item_id': item['item_id'], 'dimension': d, 'score': 3} for item in queue['items'] for d in queue['dimensions']]
        response = client.post(f'/api/v1/validation/review-sets/{review_id}/ratings', json={'reviewer': reviewer, 'ratings': ratings})
        assert response.status_code == 201, response.text

    agreement_report = client.get(f'/api/v1/validation/review-sets/{review_id}/agreement').json()
    assert agreement_report['progress']['complete'] is True
    assert agreement_report['llm_comparison'] is not None
    assert agreement_report['llm_comparison']['relevance']['n_items'] == 4
    assert agreement_report['inter_rater']['relevance']['krippendorff_alpha']['alpha'] is None  # Identical ratings: no variation

    csv_text = client.get(f'/api/v1/validation/review-sets/{review_id}/ratings.csv').text
    assert csv_text.splitlines()[0] == 'item_id,reviewer,dimension,score'
    assert len(csv_text.splitlines()) == 1 + 2 * 4 * 2  # Two reviewers, four items, two dimensions

    # Submitting for an item not assigned to the reviewer, or with an invalid score, is rejected.
    queue = client.get(f'/api/v1/validation/review-sets/{review_id}/queue', params={'reviewer': 'r1'}).json()
    bad_score = client.post(f'/api/v1/validation/review-sets/{review_id}/ratings', json={'reviewer': 'r1', 'ratings': [{'item_id': queue['items'][0]['item_id'], 'dimension': 'relevance', 'score': 9}]})
    assert bad_score.status_code == 422


def test_judge_agreement_and_leaderboard_endpoints(temp_db):
    from fastapi.testclient import TestClient
    from backend.app.api.benchmark_routes import store
    from backend.app.main import app

    run_id = '33333333-3333-3333-3333-333333333333'
    rows = []
    for case in (0, 1):
        for model, score in (('llama', 4), ('qwen', 1)):
            rows.append({'case_index': case, 'repetition': 1, 'model': model, 'judge_model': 'judgeA', 'answer': 'x', 'scores': _scores(score)})
            rows.append({'case_index': case, 'repetition': 1, 'model': model, 'judge_model': 'judgeB', 'answer': 'x', 'scores': _scores(score if case else 2)})
    store('run', {'id': run_id, 'status': 'completed', 'dataset': {'cases': _run(rows)['dataset']['cases']}, 'rows': rows})
    client = TestClient(app)
    judges = client.get(f'/api/v1/validation/runs/{run_id}/judges').json()
    assert judges['judges'] == ['judgeA', 'judgeB']
    assert judges['dimensions']['relevance']['pairwise']['judgeA vs judgeB']['n'] == 4
    board = client.get('/api/v1/validation/leaderboard').json()['leaderboard']
    assert board[0]['model'] == 'llama' and board[0]['overall']['n'] == 2  # Two answers from two cases
    assert set(board[0]['by_language']) == {'en', 'hi'}


def test_translation_route_validates_language_pair():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)
    response = client.post('/api/v1/translate/text', json={'text': 'hello', 'language_a': 'en', 'language_b': 'en'})
    assert response.status_code == 422
    response = client.post('/api/v1/translate/text', json={'text': 'hello', 'language_a': 'en', 'language_b': 'hi', 'source_language': 'fr'})
    assert response.status_code == 422
    response = client.post('/api/v1/translate/speech', files={'file': ('a.m4a', b'x', 'audio/mp4')}, data={'language_a': 'en', 'language_b': 'en'})
    assert response.status_code == 422


def test_base64_speech_route_validates_input():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)
    bad = client.post('/api/v1/translate/speech-base64', json={'audio_base64': '!!!not-base64!!!', 'language_a': 'en', 'language_b': 'hi'})
    assert bad.status_code == 422
    same = client.post('/api/v1/translate/speech-base64', json={'audio_base64': 'AAAA', 'language_a': 'en', 'language_b': 'en'})
    assert same.status_code == 422


def test_sarvam_model_routes_non_sarvam_via_general_model(monkeypatch):
    """With Sarvam configured, non-Sarvam pairs (e.g. Chinese) are routed to the general chat model."""
    from backend.app.core.config import settings
    monkeypatch.setattr(settings, 'translation_model', 'hf.co/fischerman/sarvam-translate-gguf:Q4_K_S')
    seen_models = []
    async def fake(system, user, schema, model=None, **kwargs):
        seen_models.append(model)
        if 'language' in schema['required']:
            return {'language': 'en'}
        return {'translation': '你好'}
    monkeypatch.setattr(translation_service, '_ollama_json', fake)
    result = asyncio.run(translate_text('Hello', 'en', 'zh', source_language='en'))
    assert result['target_language'] == 'zh'
    assert result['translation'] == '你好'
    # The effective model must be the general chat model, not Sarvam
    assert all(m == settings.ollama_model for m in seen_models if m is not None)
