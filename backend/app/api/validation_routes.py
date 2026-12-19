"""Research validation: blinded human review, multi-judge agreement, leaderboards and speech-noise experiments."""
import array
import csv
import io
import json
import math
import random
import re
import statistics
import sys
import threading
import wave
from collections import defaultdict
from itertools import combinations
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from scipy.stats import spearmanr, t
from starlette.datastructures import UploadFile as StarletteUpload

from backend.app.api.benchmark_routes import now, records, store
from backend.app.api.speech_routes import transcribe_audio
from backend.app.db.database import get_db_connection
from backend.app.services.evaluation_service import asr_metrics

router = APIRouter(prefix='/api/v1/validation', tags=['Research validation'])
DIMENSIONS = ('relevance', 'completeness', 'coherence', 'correctness', 'groundedness')
PSEUDONYM = re.compile(r'^[A-Za-z0-9_-]{1,40}$')
REVIEW_LOCK = threading.Lock()  # Serialize read-modify-write cycles for review submissions


# ---------------------------------------------------------------- statistics

def describe(values):
    values = [float(v) for v in values]
    n = len(values)  # Count independent case-level observations
    mean = statistics.mean(values) if n else None
    sd = statistics.stdev(values) if n > 1 else None
    margin = float(t.ppf(.975, n - 1)) * sd / math.sqrt(n) if n > 1 else None
    return dict(n=n, mean=mean, sd=sd, ci95=[mean - margin, mean + margin] if margin is not None else None)


def agreement(a, b):
    if len(a) != len(b): raise ValueError('Rating lists must be paired')
    n = len(a)  # Ratings must refer to the same responses
    if not n: return dict(n=0, exact=None, mae=None, weighted_kappa=None)
    observed = sum((x - y) ** 2 for x, y in zip(a, b)) / n
    expected = sum((x - y) ** 2 for x in a for y in b) / (n * n)
    return dict(n=n, exact=sum(x == y for x, y in zip(a, b)) / n, mae=sum(abs(x - y) for x, y in zip(a, b)) / n,
                weighted_kappa=1 - observed / expected if expected else None)  # Quadratic weights, marginal expectation


def krippendorff_interval(units):
    """Krippendorff's alpha with the interval metric. Each unit lists the ratings given to one item."""
    usable = [[float(v) for v in unit] for unit in units if len(unit) >= 2]  # Items need at least two ratings
    values = [v for unit in usable for v in unit]
    n = len(values)
    if n < 2: return dict(alpha=None, items=len(usable), ratings=n)
    observed = sum(sum((a - b) ** 2 for a in unit for b in unit) / (len(unit) - 1) for unit in usable) / n
    total, squares = sum(values), sum(v * v for v in values)
    expected = (2 * n * squares - 2 * total * total) / (n * (n - 1))  # Mean squared difference over all pairs
    if expected <= 0: return dict(alpha=None, items=len(usable), ratings=n)  # No variation: alpha undefined
    return dict(alpha=1 - observed / expected, items=len(usable), ratings=n)


def _round_half_up(value):
    return math.floor(value + 0.5)


# ---------------------------------------------------------------- storage helpers

def _get_record(kind, identifier):
    with get_db_connection() as db:
        db.execute('CREATE TABLE IF NOT EXISTS research_records (kind TEXT, id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        row = db.execute('SELECT payload FROM research_records WHERE kind=? AND id=?', (kind, str(identifier))).fetchone()
    return json.loads(row['payload']) if row else None


def _submissions(review_id):
    with get_db_connection() as db:
        db.execute('CREATE TABLE IF NOT EXISTS research_records (kind TEXT, id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        rows = db.execute("SELECT payload FROM research_records WHERE kind='review_submission' AND id LIKE ?", (f'{review_id}#sub#%',)).fetchall()
    return [json.loads(row['payload']) for row in rows]


def _load_review(identifier):
    review = _get_record('review_set', identifier)
    if review is None: raise HTTPException(404, 'Review set not found')
    return review


# ---------------------------------------------------------------- run analysis

def run_units(run):
    """Group judge rows by answer. One unit is one candidate answer, however many judges scored it."""
    units = {}
    for row in run.get('rows') or []:
        if not row.get('scores'): continue  # Failed candidates and judge errors carry no score
        key = (row['case_index'], row['repetition'], row['model'])
        units.setdefault(key, {'row': row, 'judges': {}})['judges'][row['judge_model']] = row['scores']
    return units


def unit_consensus(unit):
    """Mean across judges for each dimension of one answer."""
    result = {}
    for dimension in DIMENSIONS:
        values = [scores[dimension]['score'] for scores in unit['judges'].values() if dimension in scores]
        if values: result[dimension] = statistics.mean(values)
    return result


def run_dimensions(units):
    return [d for d in DIMENSIONS if any(d in scores for unit in units.values() for scores in unit['judges'].values())]


def _case(run, index):
    cases = (run.get('dataset') or {}).get('cases') or []
    return cases[index] if 0 <= index < len(cases) else {}


@router.get('/runs/{identifier}/statistics')
def run_statistics(identifier: UUID):
    run = records('run', identifier)  # Read immutable experiment snapshot
    groups = {}
    for row in run.get('rows') or []:
        for dimension, item in (row.get('scores') or {}).items():
            key = (row['model'], row['judge_model'], dimension)
            groups.setdefault(key, {}).setdefault(row['case_index'], []).append(item['score'])
    return {'run_id': str(identifier), 'status': run['status'],
            'groups': [dict(model=k[0], judge=k[1], dimension=k[2], **describe([statistics.mean(v) for v in cases.values()])) for k, cases in groups.items()],
            'limitation': 'Exploratory t intervals over case means; assumes independent sampled cases, no multiplicity adjustment. Not a significance or equivalence test.'}


@router.get('/runs/{identifier}/judges')
def judge_agreement(identifier: UUID):
    """Agreement between LLM judges on the same answers, to detect single-judge bias."""
    run = records('run', identifier)
    units = run_units(run)
    judges = sorted({judge for unit in units.values() for judge in unit['judges']})
    dimensions = {}
    for dimension in run_dimensions(units):
        pairs = {}
        for a, b in combinations(judges, 2):
            xs, ys = [], []
            for unit in units.values():
                if dimension in unit['judges'].get(a, {}) and dimension in unit['judges'].get(b, {}):
                    xs.append(unit['judges'][a][dimension]['score']); ys.append(unit['judges'][b][dimension]['score'])
            if xs: pairs[f'{a} vs {b}'] = agreement(xs, ys)
        alpha = krippendorff_interval([[s[dimension]['score'] for s in unit['judges'].values() if dimension in s] for unit in units.values()])
        dimensions[dimension] = {'pairwise': pairs, 'krippendorff_alpha': alpha}
    return {'run_id': str(identifier), 'judges': judges, 'dimensions': dimensions,
            'limitation': 'Judge agreement on shared answers; high agreement does not prove correctness, and judges from one model family may share bias.'}


@router.get('/leaderboard')
def leaderboard():
    """Judge-consensus leaderboard across completed runs, with per-language and per-dimension breakdowns."""
    entries = {}
    for run in records('run'):
        if run.get('status') != 'completed': continue
        for (case_index, _repetition, model), unit in run_units(run).items():
            consensus = unit_consensus(unit)
            if not consensus: continue
            entry = entries.setdefault(model, {'runs': set(), 'judges': set(), 'units': [], 'by_language': defaultdict(list), 'by_dimension': defaultdict(list)})
            entry['runs'].add(run['id']); entry['judges'].update(unit['judges'])
            overall = statistics.mean(consensus.values())
            entry['units'].append(overall)
            entry['by_language'][_case(run, case_index).get('language', 'unspecified')].append(overall)
            for dimension, value in consensus.items(): entry['by_dimension'][dimension].append(value)
    board = [{'model': model, 'runs': len(e['runs']), 'judges': sorted(e['judges']), 'units': len(e['units']),
              'overall': describe(e['units']),
              'by_language': {k: describe(v) for k, v in sorted(e['by_language'].items())},
              'by_dimension': {k: describe(v) for k, v in sorted(e['by_dimension'].items())}} for model, e in entries.items()]
    board.sort(key=lambda row: row['overall']['mean'] or 0, reverse=True)
    return {'leaderboard': board, 'limitation': 'Scores average judge consensus across available dimensions; runs with different judges or datasets are pooled only by model name. Not a significance test.'}


# ---------------------------------------------------------------- legacy unblinded ratings (deprecated)

class Rating(BaseModel):
    row_index: int = Field(ge=0)
    dimension: str
    score: int = Field(ge=0, le=4, strict=True)


class HumanRatings(BaseModel):
    reviewer: str = Field(min_length=1, max_length=80)
    ratings: list[Rating] = Field(min_length=1, max_length=500)


@router.post('/runs/{identifier}/human', status_code=201, deprecated=True)
def human(identifier: UUID, request: HumanRatings):
    """Deprecated: ratings are attached to judge rows and are not blinded. Use the review-set workflow."""
    run = records('run', identifier)
    if run['status'] != 'completed': raise HTTPException(409, 'Complete the run first')
    groups, seen = {}, set()
    for rating in request.ratings:
        if rating.dimension not in DIMENSIONS or rating.row_index >= len(run['rows']): raise HTTPException(422, 'Invalid rating')
        row = run['rows'][rating.row_index]
        unit_key = (row['case_index'], row['repetition'], row['model'], rating.dimension)
        if unit_key in seen: raise HTTPException(422, 'Duplicate rating for the same answer and dimension')  # One human rating per answer
        seen.add(unit_key)
        item = (row.get('scores') or {}).get(rating.dimension)
        if item is None: raise HTTPException(422, 'No corresponding judge score')
        groups.setdefault((row['model'], row['judge_model'], rating.dimension), []).append((rating.score, item['score']))
    result = dict(id=str(uuid4()), created_at=now(), run_id=str(identifier), reviewer=request.reviewer, ratings=request.model_dump()['ratings'],
                  groups=[dict(model=k[0], judge=k[1], dimension=k[2], **agreement([x for x, _ in v], [y for _, y in v])) for k, v in groups.items()],
                  deprecated=True)
    store('human', result)
    return result


@router.get('/human')
def human_reports():
    return records('human')


# ---------------------------------------------------------------- blinded review sets

class ReviewSetCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    run_id: UUID
    reviewers: list[str] = Field(min_length=1, max_length=200)
    raters_per_item: int = Field(default=2, ge=1, le=5)
    max_items: int = Field(default=200, ge=1, le=2000)
    seed: int = Field(default=42, ge=0, le=2**31 - 1)

    @field_validator('reviewers')
    @classmethod
    def reviewers_valid(cls, value):
        if len(set(value)) != len(value) or any(not PSEUDONYM.fullmatch(name) for name in value):
            raise ValueError('Reviewer pseudonyms must be unique and use only letters, digits, underscore or hyphen (max 40 characters).')
        return value

    @model_validator(mode='after')
    def enough_reviewers(self):
        if self.raters_per_item > len(self.reviewers): raise ValueError('raters_per_item cannot exceed the number of reviewers.')
        return self


class RatingIn(BaseModel):
    item_id: str = Field(min_length=1, max_length=64)
    dimension: str = Field(min_length=1, max_length=32)
    score: int = Field(ge=0, le=4, strict=True)


class RatingSubmission(BaseModel):
    reviewer: str = Field(min_length=1, max_length=40)
    ratings: list[RatingIn] = Field(min_length=1, max_length=2000)


def plan_review(run, units, reviewers, raters_per_item, max_items, seed):
    """Select and order answers, then assign each to raters_per_item reviewers in a cyclic, balanced way.

    Returns reviewer-visible items (no model or judge fields) and a private key with judge scores.
    """
    keys = sorted(units)  # Deterministic order before the seeded shuffle
    random.Random(seed).shuffle(keys)  # Reviewers cannot infer model or case order
    keys = keys[:max_items]
    items, private = [], {}
    for index, key in enumerate(keys):
        item_id = uuid4().hex[:12]
        case = _case(run, key[0])
        assigned = [reviewers[(index + offset) % len(reviewers)] for offset in range(raters_per_item)]
        items.append({'item_id': item_id, 'question': case.get('question'), 'reference': case.get('reference'),
                      'language': case.get('language'), 'answer': units[key]['row']['answer'], 'assigned_to': assigned})
        private[item_id] = {'case_index': key[0], 'repetition': key[1], 'model': key[2],
                            'judges': {judge: {d: s[d]['score'] for d in s} for judge, s in units[key]['judges'].items()}}
    return items, private


def _progress(review, submissions):
    by_reviewer = {s['reviewer']: s for s in submissions}
    dimensions = review['dimensions']
    rows = []
    for name in review['reviewers']:
        assigned = [item['item_id'] for item in review['items'] if name in item['assigned_to']]
        ratings = (by_reviewer.get(name) or {}).get('ratings', {})
        complete = sum(1 for item_id in assigned if all(d in ratings.get(item_id, {}) for d in dimensions))
        rows.append({'reviewer': name, 'assigned_items': len(assigned), 'complete_items': complete,
                     'ratings_recorded': sum(len(v) for v in ratings.values())})
    total = sum(r['assigned_items'] for r in rows)
    done = sum(r['complete_items'] for r in rows)
    return {'reviewers': rows, 'assignments_total': total, 'assignments_complete': done, 'complete': total > 0 and done == total}


def _summary(review, submissions):
    return {'id': review['id'], 'created_at': review['created_at'], 'run_id': review['run_id'], 'reviewers': review['reviewers'],
            'raters_per_item': review['raters_per_item'], 'seed': review['seed'], 'dimensions': review['dimensions'],
            'item_count': len(review['items']), 'protocol': review['protocol'], 'progress': _progress(review, submissions)}


def _llm_comparison(dimensions, ratings_by_item, private_items):
    result = {}
    for dimension in dimensions:
        human_means, judge_means = [], []
        for item_id, by_reviewer in ratings_by_item.items():
            human = [scores[dimension] for scores in by_reviewer.values() if dimension in scores]
            info = private_items.get(item_id)
            judges = [j[dimension] for j in info['judges'].values() if dimension in j] if info else []
            if human and judges:
                human_means.append(statistics.mean(human)); judge_means.append(statistics.mean(judges))
        rho = None
        if len(human_means) >= 3:
            value = float(spearmanr(human_means, judge_means).statistic)
            rho = value if math.isfinite(value) else None  # Constant inputs yield NaN
        result[dimension] = {
            'n_items': len(human_means), 'spearman_rho': rho,
            'human_mean': describe(human_means), 'judge_mean': describe(judge_means),
            'bias_judge_minus_human': describe([j - h for h, j in zip(human_means, judge_means)]),
            'rounded_agreement': agreement([_round_half_up(h) for h in human_means], [_round_half_up(j) for j in judge_means]),
        }
    return result


@router.post('/review-sets', status_code=201)
def create_review_set(request: ReviewSetCreate):
    run = records('run', request.run_id)
    if run.get('status') != 'completed': raise HTTPException(409, 'Complete the run first')
    units = run_units(run)
    if not units: raise HTTPException(422, 'Run has no scored answers to review')
    dimensions = run_dimensions(units)
    items, private = plan_review(run, units, request.reviewers, request.raters_per_item, request.max_items, request.seed)
    review_id = str(uuid4())
    review = {'id': review_id, 'created_at': now(), 'run_id': str(request.run_id), 'reviewers': request.reviewers,
              'raters_per_item': request.raters_per_item, 'seed': request.seed, 'dimensions': dimensions, 'items': items,
              'protocol': 'Blinded: reviewers see the question, reference (if any) and answer only. Model names and judge scores are withheld until every assignment is rated.'}
    with REVIEW_LOCK:
        store('review_set', review)
        store('review_key', {'id': f'{review_id}#key', 'items': private})  # Judge data stays server-side
    return _summary(review, [])


@router.get('/review-sets')
def list_review_sets():
    return [_summary(review, _submissions(review['id'])) for review in records('review_set')]


@router.get('/review-sets/{identifier}')
def get_review_set(identifier: UUID):
    review = _load_review(identifier)
    return _summary(review, _submissions(review['id']))


@router.get('/review-sets/{identifier}/queue')
def reviewer_queue(identifier: UUID, reviewer: str):
    review = _load_review(identifier)
    if reviewer not in review['reviewers']: raise HTTPException(404, 'Reviewer is not assigned to this review set')
    submission = _get_record('review_submission', f"{review['id']}#sub#{reviewer}") or {'ratings': {}}
    queue = []
    for item in review['items']:
        if reviewer not in item['assigned_to']: continue
        mine = submission['ratings'].get(item['item_id'], {})
        queue.append({'item_id': item['item_id'], 'question': item['question'], 'reference': item['reference'],
                      'language': item['language'], 'answer': item['answer'], 'ratings': mine,
                      'complete': all(d in mine for d in review['dimensions'])})
    return {'review_set_id': review['id'], 'reviewer': reviewer, 'dimensions': review['dimensions'], 'items': queue}


@router.post('/review-sets/{identifier}/ratings', status_code=201)
def submit_ratings(identifier: UUID, request: RatingSubmission):
    review = _load_review(identifier)
    if request.reviewer not in review['reviewers']: raise HTTPException(404, 'Reviewer is not assigned to this review set')
    assigned = {item['item_id'] for item in review['items'] if request.reviewer in item['assigned_to']}
    dimensions = set(review['dimensions'])
    seen = set()
    for rating in request.ratings:
        if rating.item_id not in assigned: raise HTTPException(422, 'Rating refers to an item not assigned to this reviewer')
        if rating.dimension not in dimensions: raise HTTPException(422, f'Unknown dimension: {rating.dimension}')
        if (rating.item_id, rating.dimension) in seen: raise HTTPException(422, 'Duplicate rating in one submission')
        seen.add((rating.item_id, rating.dimension))
    with REVIEW_LOCK:  # Merge with earlier submissions by the same reviewer; later values correct earlier ones
        submission = _get_record('review_submission', f"{review['id']}#sub#{request.reviewer}") or {
            'id': f"{review['id']}#sub#{request.reviewer}", 'review_set_id': review['id'], 'reviewer': request.reviewer, 'ratings': {}}
        for rating in request.ratings:
            submission['ratings'].setdefault(rating.item_id, {})[rating.dimension] = rating.score
        submission['updated_at'] = now()
        store('review_submission', submission)
    return {'review_set_id': review['id'], 'reviewer': request.reviewer, 'accepted': len(request.ratings),
            'progress': _progress(review, _submissions(review['id']))}


@router.get('/review-sets/{identifier}/agreement')
def review_agreement(identifier: UUID):
    """Inter-rater reliability always; LLM comparison only after every assignment is rated (blinding)."""
    review = _load_review(identifier)
    submissions = _submissions(review['id'])
    progress = _progress(review, submissions)
    ratings_by_item = defaultdict(dict)
    for submission in submissions:
        for item_id, scores in submission['ratings'].items():
            ratings_by_item[item_id][submission['reviewer']] = scores
    inter_rater = {}
    for dimension in review['dimensions']:
        units = [[scores[dimension] for scores in by_reviewer.values() if dimension in scores] for by_reviewer in ratings_by_item.values()]
        pairs = defaultdict(lambda: ([], []))
        for by_reviewer in ratings_by_item.values():
            for a, b in combinations(sorted(by_reviewer), 2):
                if dimension in by_reviewer[a] and dimension in by_reviewer[b]:
                    pairs[f'{a} vs {b}'][0].append(by_reviewer[a][dimension]); pairs[f'{a} vs {b}'][1].append(by_reviewer[b][dimension])
        inter_rater[dimension] = {'krippendorff_alpha': krippendorff_interval(units),
                                  'pairwise': {name: agreement(x, y) for name, (x, y) in pairs.items()}}
    comparison, reason = None, None
    if progress['complete']:
        key = _get_record('review_key', f"{review['id']}#key") or {'items': {}}
        comparison = _llm_comparison(review['dimensions'], ratings_by_item, key['items'])
    else:
        reason = 'Blinded review incomplete; judge scores stay hidden until every assignment is rated.'
    return {'review_set_id': review['id'], 'progress': progress, 'inter_rater': inter_rater,
            'llm_comparison': comparison, 'llm_comparison_reason': reason,
            'limitation': 'Alpha and kappa describe reviewer consistency, not correctness. Human means are compared with judge means at the answer level; small samples give wide intervals.'}


@router.get('/review-sets/{identifier}/ratings.csv')
def export_ratings(identifier: UUID):
    review = _load_review(identifier)  # Exports human ratings only, never judge scores
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(['item_id', 'reviewer', 'dimension', 'score'])
    for submission in sorted(_submissions(review['id']), key=lambda s: s['reviewer']):
        for item_id, scores in submission['ratings'].items():
            for dimension, score in scores.items():
                writer.writerow([item_id, submission['reviewer'], dimension, score])
    return Response(buffer.getvalue(), media_type='text/csv',
                    headers={'Content-Disposition': f'attachment; filename="review-{review["id"]}.csv"'})


# ---------------------------------------------------------------- speech-noise experiments

def noisy_wav(raw, snr, seed=42):
    with wave.open(io.BytesIO(raw), 'rb') as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1 or not 0 < w.getnframes() / w.getframerate() <= 30: raise ValueError('Require mono PCM16 WAV, up to 30 seconds')
        rate = w.getframerate(); samples = array.array('h', w.readframes(w.getnframes()))
    if sys.byteorder != 'little': samples.byteswap()
    power = sum(x * x for x in samples) / len(samples)
    if not power: raise ValueError('Silent input')
    rng = random.Random(seed); noise = [rng.gauss(0, 1) for _ in samples]
    scale = math.sqrt(power / (10 ** (snr / 10)) / (sum(x * x for x in noise) / len(noise)))
    mixed = [x + y * scale for x, y in zip(samples, noise)]
    gain = min(1, 32767 / max(abs(x) for x in mixed))  # Avoid clipping by scaling signal and noise together
    output = array.array('h', (round(x * gain) for x in mixed))
    if sys.byteorder != 'little': output.byteswap()
    stream = io.BytesIO()
    with wave.open(stream, 'wb') as w: w.setparams((1, 2, rate, 0, 'NONE', 'not compressed')); w.writeframes(output.tobytes())
    return stream.getvalue()


@router.post('/noise')
async def noise_experiment(file: UploadFile = File(...), reference: str = Form(..., min_length=1, max_length=4000), language: str = Form('auto')):
    raw = await file.read(5 * 1024 * 1024 + 1)
    await file.close()  # Bound input size
    if len(raw) > 5 * 1024 * 1024: raise HTTPException(413, 'Maximum 5 MiB')
    try: variants = [('clean', raw)] + [(str(s), noisy_wav(raw, s)) for s in (20, 10, 0)]
    except (ValueError, wave.Error, EOFError, ZeroDivisionError) as exc: raise HTTPException(422, str(exc)) from exc
    rows = []
    for condition, data in variants:
        upload = StarletteUpload(io.BytesIO(data), filename='sample.wav')
        try:
            result = await transcribe_audio(file=upload, language=language, word_timestamps=False)
            result = result.model_dump() if hasattr(result, 'model_dump') else result
            rows.append(dict(condition=condition, transcript=result['transcript'], metrics=asr_metrics(reference, result['transcript'])))
        except Exception as exc:  # One failed condition must not discard the others
            rows.append(dict(condition=condition, error=str(getattr(exc, 'detail', exc)) or type(exc).__name__))
        finally:
            await upload.close()
    report = dict(id=str(uuid4()), created_at=now(), reference=reference, language=language, seed=42, rows=rows,
                  limitation='Synthetic Gaussian noise; nominal pre-quantization SNR; single recording, no population inference.')
    store('noise', report)
    return report
