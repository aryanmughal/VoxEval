# VoxEval AI — Release candidate 1.0

## Purpose and architecture
Evaluate speech conversational AI using a local Whisper → Ollama → Piper pipeline, FastAPI orchestration, SQLite persistence and a Next.js interface. Semantic scores are reference-relative model assessments, not verified truth. WER/CER use NFC, case folding and collapsed whitespace; CER includes spaces. Acoustic metrics are signal descriptors, not perceptual quality scores.

## Research protocol
Freeze model digests, dataset and rubric; use independent judges where feasible. Record failures separately, retain raw observations and export JSON/CSV/HTML. Compare case-level means rather than counting repeated judge calls as independent observations. The validation module reports exploratory t intervals, exact agreement, MAE and quadratic weighted kappa. Obtain consent for human recordings and ratings; use pseudonyms and independent ratings before revealing judge scores. Noise experiments use seeded Gaussian noise at nominal 20/10/0 dB and a clean control. Report quantization, language, hardware and sample selection limitations. Do not claim significance, generalization or human validation until actual evidence exists.

## Final validation
From root with the existing virtual environment: `python -m pytest -q`. From frontend: `npm run validate` (stop the development server first). Existing demo-oriented browser tests may need migration to live API mocks; investigate failures rather than removing assertions. Run a production build and smoke test all four laboratories, voice playback and report exports. Record actual counts and failures in release notes.

## Local production deployment (Windows)
Keep Ollama running and models installed. Start backend from root: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`. In frontend run `npm ci`, `npm run build`, then `npm run start -- --hostname 127.0.0.1 --port 3000`. Preserve existing environment configuration and FFmpeg/Piper/Whisper assets. Back up SQLite with its online backup API or stop backend before copying database and WAL files. Keep local data and secrets out of Git. This is a single-user local deployment, not an authenticated public service. Do not expose ports to the internet. Public deployment requires authentication, authorization, HTTPS, quotas, privacy controls, durable job handling and appropriate compute.

## Academic report outline
Abstract; problem statement; objectives; literature review (verify references); architecture; implementation; experimental protocol; actual results and uncertainty; limitations; conclusion; future work. Include screenshots and actual exported tables after local verification. Do not substitute sample results for measurements.

## Remaining limitations
No durable job resumption, independent fact checking, blinded rating workflow, formal paired hypothesis tests, perceptual speech quality or interruption robustness in this patch. Human rating records are manually entered. Noise endpoint is synchronous from the browser perspective and may hit proxy timeouts. Multi-model and human studies require actual experiments. No public deployment or GitHub publication has been performed.

## Update: validation scale-up, speech descriptors and mobile interpreter
- Blinded review sets (`/api/v1/validation/review-sets`): balanced, seeded assignment; reviewers see question, reference and answer only. Judge scores and model names are withheld until every assignment is rated. Inter-rater Krippendorff alpha and pairwise weighted kappa are always available; LLM-versus-human comparison (Spearman, bias, rounded agreement) only after completion.
- Multi-judge agreement (`/runs/{id}/judges`) and a judge-consensus leaderboard with per-language and per-dimension breakdowns (`/leaderboard`).
- Speech descriptors added to `/api/v1/evaluations/acoustic`: percentile SNR estimate, pauses, voiced fraction, speaking rate (with transcript), spectral centroid and 85% rolloff. These are signal descriptors, not MOS/PESQ/POLQA.
- Grounding proxy in evaluations: numbers and mid-sentence capitalized words absent from the reference. Not a factuality judgment.
- Two-way interpreter endpoints (`/api/v1/translate/speech`, `/api/v1/translate/text`) and an Expo app in `mobile/`.
- Deprecated: `/runs/{id}/human` (unblinded, per judge row). Use review sets.

### Not implemented
Real-time conversation evaluation, emotion/sentiment analysis, adversarial scenario generation, interruption-handling tests, automated research report generation, and Indian-accent-specific corpora. Per-language breakdown exists only where the dataset supplies a language label. Human validation still requires real reviewers, consent and recruited samples before any claim is made.
