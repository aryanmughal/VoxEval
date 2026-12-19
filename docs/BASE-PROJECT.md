# VoxEval AI

Real-time speech interpretation and AI conversation platform. Transcribes, translates, and speaks language pairs using local models — no cloud API keys required.

Three modules ship together:

| Module | Stack | Purpose |
|--------|-------|---------|
| **Backend** | FastAPI + Python 3.11 | Whisper STT, Ollama translation/chat, Piper TTS |
| **Frontend** | Next.js 16 | Web interpreter, Studio chat, blinded evaluation |
| **Mobile** | Expo SDK 58 (React Native) | Portable interpreter + Studio on Android/iOS |

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | **3.11.x** | 3.12+ breaks ctranslate2 / piper-tts wheels |
| Node.js | 20 LTS | For frontend and mobile dev |
| [Ollama](https://ollama.com) | latest | Local LLM inference |
| Expo Go | latest | Mobile preview (Android/iOS) |

### Python models to download once

```powershell
# Whisper small (multilingual STT — ~466 MB)
# Run from project root with venv active:
python -c "from faster_whisper import WhisperModel; WhisperModel('small', compute_type='int8')"

# Piper TTS English voice (~65 MB) — download to models/piper/
# https://github.com/rhasspy/piper/releases — grab en_US-lessac-medium.onnx + .json
```

### Ollama models to pull

```powershell
ollama pull qwen2.5:3b          # general chat + non-Indic translation
# For Indic language pairs (Hindi, Urdu, Bengali, Marathi, etc.):
ollama pull hf.co/fischerman/sarvam-translate-gguf:Q4_K_S
```

---

## Setup

```powershell
# 1. Clone / unzip the project, then from the project root:
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Frontend
cd frontend
npm install
cd ..

# 3. Mobile
cd mobile
npm install
cd ..
```

### Environment file

Create `.env` in the project root (never commit this file):

```dotenv
# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b

# Optional: separate model for Indic translation
# TRANSLATION_MODEL=hf.co/fischerman/sarvam-translate-gguf:Q4_K_S

# Whisper
WHISPER_MODEL=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8

# Piper TTS
TTS_MODEL=en_US-lessac-medium
TTS_MODEL_DIRECTORY=models/piper
TTS_OUTPUT_DIRECTORY=data/tts
```

All keys are optional — the defaults in `backend/app/core/config.py` apply when a key is absent.

---

## Running

Open **three** terminal tabs from the project root.

### Terminal 1 — Backend

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

> Use `--host 0.0.0.0` so the mobile app can reach the backend over LAN. Do **not** expose port 8000 beyond your local network — the backend has no authentication.

Verify: `Invoke-RestMethod http://localhost:8000/health`

### Terminal 2 — Ollama

```powershell
ollama serve
# If Ollama is already running as a service, this returns immediately.
# Confirm: ollama list
```

### Terminal 3 — Frontend (web)

```powershell
cd frontend
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://127.0.0.1:3000` in a browser.

### Mobile app

```powershell
cd mobile
npx expo start
```

Scan the QR code with **Expo Go** (Android or iOS).

In the app, open **Settings**, enter `http://<your-PC-LAN-IP>:8000`, tap **Test connection**, then save.  
Find your LAN IP: `ipconfig` → IPv4 address of the Wi-Fi or Ethernet adapter.

> Android Expo Go blocks plain `http://` traffic by default. For a production build, enable cleartext traffic via `expo-build-properties` in `app.json` and restrict it to your LAN.

---

## Language support

| Language | Interpreter | Studio |
|----------|------------|--------|
| English | ✓ | ✓ |
| Hindi | ✓ (Sarvam) | ✓ |
| Chinese (Mandarin) | ✓ (qwen2.5:3b) | ✓ |
| Urdu | ✓ (Sarvam) | ✓ |
| Marathi | ✓ (Sarvam) | ✓ |
| Bengali | ✓ (Sarvam) | ✓ |
| Tamil | ✓ (Sarvam) | ✓ |
| Telugu | ✓ (Sarvam) | ✓ |
| Gujarati | ✓ (Sarvam) | ✓ |
| Kannada | ✓ (Sarvam) | ✓ |
| Malayalam | ✓ (Sarvam) | ✓ |
| Punjabi | ✓ (Sarvam) | ✓ |
| Arabic | ✓ (qwen2.5:3b) | ✓ |

Translation routing:
- **Both languages in Sarvam list** → Sarvam GGUF model (plain-prompt path)
- **Any non-Sarvam language** → `qwen2.5:3b` JSON-schema path

TTS (Piper) is English-only. Non-English translations are shown as text on mobile and auto-played only on the web frontend via the backend TTS endpoint.

---

## Project layout

```
VoxEvalAI/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI route handlers
│   │   ├── core/           # Settings (config.py)
│   │   └── services/       # translation_service, tts_service, …
│   └── main.py
├── frontend/               # Next.js 16 web app
│   └── src/
│       ├── app/            # Pages (interpreter, studio, evaluation)
│       ├── components/
│       └── lib/api/        # Backend client, streaming
├── mobile/                 # Expo SDK 58 app
│   └── src/
│       ├── app/            # Expo Router screens (index, studio, settings)
│       └── lib/            # API client, useInterpreter, languages
├── models/
│   └── piper/              # Piper voice files (.onnx + .json)
├── data/
│   └── tts/                # Generated TTS audio (auto-created)
├── tests/                  # pytest suite (456+ tests)
├── .env                    # Local config — never commit
├── requirements.txt        # Pinned Python deps (Python 3.11, Windows x64)
└── requirements-lock.txt   # Same content, kept as a secondary reference
```

---

## Testing

```powershell
# Backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests/ -x -q

# Frontend TypeScript
cd frontend && npx tsc --noEmit

# Mobile TypeScript
cd mobile && npx tsc --noEmit
```

Expected: **456 passed** (backend pytest).

---

## Mobile development build (optional)

Expo Go only supports bundled native modules. If you add a library with native code:

```powershell
cd mobile
npx expo run:android   # local Android build (requires Android Studio + SDK)
# or via EAS cloud build:
npx eas-cli build --profile development --platform android
```

---

## Limitations

- **TTS is English-only** (Piper). Non-English speech is shown as text.
- **Translation latency**: several seconds per turn on CPU (Whisper small + Ollama).
- **No authentication**: do not expose port 8000 on a public or shared network.
- **Language detection**: limited to the two selected languages; short or code-mixed utterances may be misdetected.
- **Hindi / Indic accuracy in Studio**: `qwen2.5:3b` is a 3B model. Indic instruction-following is weaker than English; use a larger model (`qwen2.5:7b` or above) for higher quality.
