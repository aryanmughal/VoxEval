# VoxEval Interpreter (Expo)

Two-way conversation interpreter for Android and iOS. It connects to the same FastAPI backend as the web app.

Flow per turn: detect the speaker's language (Whisper, automatic) → transcribe → translate into the other selected language (local Ollama model) → speak the translation on the phone.

## Start the backend for LAN access

The phone must reach the computer, so start the backend on all interfaces (Windows PowerShell, from the project root):

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Find the computer's LAN address with `ipconfig` (IPv4 address of the Wi-Fi adapter). Allow Python through the Windows firewall on private networks only. The backend has no authentication, so do not use this on public networks or expose it to the internet.

## Run the app

```powershell
cd mobile
npm install
npx expo start
```

Scan the QR code with Expo Go (Android or iOS), or use a development build. Then open **Settings**, enter `http://<computer-LAN-IP>:8000`, tap **Test connection**, choose the two languages and save.

Android Expo Go and release builds may block plain `http://` traffic. For a local build, enable cleartext traffic for the LAN backend (for example with `expo-build-properties`) and keep it limited to your own network.

## Using the interpreter

1. Place the phone between the two speakers.
2. Tap **Start conversation**. The app listens continuously.
3. Each person speaks naturally. A pause of about 0.9 s ends the utterance.
4. The original and translation appear, and the translation is spoken aloud. Listening pauses while the phone speaks, to avoid echo.
5. Use the text box to test translation without a microphone.

## Limitations

- Turn-based, not streaming: each utterance waits for transcription and translation. Expect several seconds per turn on CPU.
- Endpointing uses a fixed loudness threshold (`SPEECH_THRESHOLD_DB` in `src/lib/useInterpreter.ts`). Adjust it for noisy rooms.
- Language detection is limited to the two selected languages. Short or code-mixed utterances can be misdetected; the app reports the mismatch instead of guessing.
- Speech output depends on the voices installed on the phone. If a language has no voice, the text is shown but may not be spoken.
- Translation quality depends on the local model. Use a human interpreter for medical, legal or safety-critical conversations.
- No account, encryption or authentication layer beyond the local network.

## Project layout

- `src/app/` — Expo Router screens (`index.tsx` interpreter, `settings.tsx`, `_layout.tsx` tabs)
- `src/lib/api.ts` — backend client (`/health`, `/api/v1/translate/speech`, `/api/v1/translate/text`)
- `src/lib/useInterpreter.ts` — recording, endpointing, translation and speech state machine
- `src/lib/settings.ts` — persisted backend address and languages
- `src/lib/languages.ts` — language codes and BCP 47 speech tags

## Checks

```powershell
npx tsc --noEmit
npx expo-doctor
npx expo export --platform android --output-dir ..\exports\android
```
