import { AudioModule, RecordingPresets, setAudioModeAsync, useAudioRecorder } from 'expo-audio';
import * as Speech from 'expo-speech';
import { useCallback, useEffect, useRef, useState } from 'react';

import { translateSpeech, translateText, TranslationTurn } from './api';
import { speechTagFor } from './languages';
import { Settings } from './settings';

// Hands-free endpointing thresholds. Metering is in dBFS; quiet rooms sit near -50 dB and speech near -30 to -20 dB.
export const SPEECH_THRESHOLD_DB = -40;
export const SILENCE_END_MS = 900; // Silence that ends an utterance
export const MIN_UTTERANCE_MS = 500; // Shorter bursts are treated as noise
export const MAX_UTTERANCE_MS = 20_000; // Hard cap so a long monologue is still delivered
const TICK_MS = 100;
const SPEECH_START_TIMEOUT_MS = 4_000; // If the phone has not started speaking by then, move on

const RECORDING_OPTIONS = { ...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true };

export type Phase = 'off' | 'listening' | 'recording' | 'processing' | 'speaking';

export type ConversationMessage = {
  id: string;
  original: string;
  translation: string;
  fromLanguage: string;
  toLanguage: string;
  createdAt: number;
};

let messageCounter = 0;

const voiceCache = new Map<string, boolean>();

/** Checks whether the device has a voice for a BCP 47 tag; the result is cached per language. */
async function hasVoiceFor(tag: string): Promise<boolean> {
  const prefix = tag.split('-')[0].toLowerCase();
  if (voiceCache.has(prefix)) return voiceCache.get(prefix) as boolean;
  try {
    const voices = await Speech.getAvailableVoicesAsync();
    const found = voices.some((voice) => voice.language.toLowerCase().startsWith(prefix));
    voiceCache.set(prefix, found);
    return found;
  } catch {
    return true; // Unknown capability: attempt to speak and report errors through callbacks
  }
}

function describeError(error: unknown): string {
  return error instanceof Error ? error.message : 'Unexpected error.';
}

/** Prepares the recorder for one utterance. A recorder left prepared by an earlier attempt is stopped and prepared again. */
async function prepareRecorderWith(recorder: { prepareToRecordAsync: () => Promise<void>; stop: () => Promise<void> }) {
  try {
    await recorder.prepareToRecordAsync();
  } catch {
    await recorder.stop().catch(() => undefined);
    await recorder.prepareToRecordAsync();
  }
}

export function useInterpreter(settings: Settings) {
  const recorder = useAudioRecorder(RECORDING_OPTIONS);
  const [phase, setPhase] = useState<Phase>('off');
  const [level, setLevel] = useState(-160);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Refs hold what the interval callback needs, so it never reads stale state.
  const phaseRef = useRef<Phase>('off');
  const settingsRef = useRef(settings);
  const recorderRef = useRef(recorder);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const utteranceRef = useRef({ startedAt: 0, lastVoiceAt: 0, heardSpeech: false });
  useEffect(() => {
    settingsRef.current = settings;
    recorderRef.current = recorder;
  }, [settings, recorder]);

  const prepareRecorder = () => prepareRecorderWith(recorderRef.current);

  const setPhaseBoth = (next: Phase) => {
    phaseRef.current = next;
    setPhase(next);
  };

  /** Returns to listening when a conversation is running, otherwise to idle. */
  const resumeListening = useCallback(() => {
    setPhaseBoth(timerRef.current ? 'listening' : 'off');
  }, []);

  /** Speaks text on the phone. Recording is released first so the speaker can use the audio session. */
  const speak = useCallback(async (text: string, tag: string) => {
    setPhaseBoth('speaking');
    await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true }).catch(() => undefined);
    let started = false;
    let watchdog: ReturnType<typeof setTimeout> | null = null;
    const finish = () => {
      if (watchdog) clearTimeout(watchdog);
      resumeListening();
    };
    watchdog = setTimeout(() => {
      if (started) return;
      Speech.stop().catch(() => undefined);
      setError('The phone did not start speaking. Check the media volume and the text-to-speech settings.');
      finish();
    }, SPEECH_START_TIMEOUT_MS);
    Speech.speak(text, {
      language: tag,
      onStart: () => {
        started = true;
        if (watchdog) clearTimeout(watchdog);
      },
      onDone: finish,
      onStopped: finish,
      onError: () => {
        setError('The phone could not speak the translation.');
        finish();
      },
    });
  }, [resumeListening]);

  const deliver = useCallback(async (turn: TranslationTurn) => {
    setMessages((previous) => [
      ...previous,
      {
        id: `m${++messageCounter}`,
        original: turn.original ?? turn.transcript ?? '',
        translation: turn.translation,
        fromLanguage: turn.source_language,
        toLanguage: turn.target_language,
        createdAt: Date.now(),
      },
    ]);
    const tag = speechTagFor(turn.target_language);
    if (!(await hasVoiceFor(tag))) {
      setError(`No text-to-speech voice for ${tag} on this phone. Check your device speech settings. Your translated text is still available.`);
      resumeListening();
      return;
    }
    await speak(turn.translation, tag);
  }, [resumeListening, speak]);

  const finishUtterance = useCallback(async () => {
    setPhaseBoth('processing'); // Ticks ignore audio until this turn is complete
    const utterance = utteranceRef.current;
    let uri: string | null = null;
    try {
      await recorderRef.current.stop();
      uri = recorderRef.current.uri;
    } catch {
      uri = null;
    }
    const duration = Date.now() - utterance.startedAt;
    if (!uri || !utterance.heardSpeech || duration < MIN_UTTERANCE_MS) {
      resumeListening();
      return;
    }
    try {
      const { backendUrl, languageA, languageB } = settingsRef.current;
      const turn = await translateSpeech(backendUrl, uri, languageA, languageB);
      if (!timerRef.current) return; // Conversation stopped while translating
      setError(null);
      await deliver(turn);
    } catch (caught) {
      setError(describeError(caught));
      resumeListening();
    }
  }, [deliver, resumeListening]);

  const startUtterance = useCallback(async () => {
    setPhaseBoth('recording'); // Claim the turn before awaiting so ticks cannot start a second recording
    utteranceRef.current = { startedAt: Date.now(), lastVoiceAt: 0, heardSpeech: false };
    try {
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await prepareRecorder();
      recorderRef.current.record();
    } catch (caught) {
      setError(describeError(caught));
      resumeListening();
    }
  }, [resumeListening]);

  const tick = useCallback(() => {
    const current = phaseRef.current;
    if (current === 'off' || current === 'processing' || current === 'speaking') return;
    const status = recorderRef.current.getStatus();
    const db = status.metering ?? -160;
    setLevel(db);
    if (current === 'listening') {
      void startUtterance();
      return;
    }
    const now = Date.now();
    const utterance = utteranceRef.current;
    if (db > SPEECH_THRESHOLD_DB) {
      utterance.heardSpeech = true;
      utterance.lastVoiceAt = now;
    }
    const elapsed = now - utterance.startedAt;
    const silentFor = now - utterance.lastVoiceAt;
    if ((utterance.heardSpeech && silentFor > SILENCE_END_MS) || elapsed > MAX_UTTERANCE_MS) {
      void finishUtterance();
    }
  }, [finishUtterance, startUtterance]);

  const start = useCallback(async () => {
    setError(null);
    try {
      const permission = await AudioModule.requestRecordingPermissionsAsync();
      if (!permission.granted) {
        setError('Allow microphone access in device settings, or type a sentence below.');
        return;
      }
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
    } catch (caught) {
      setError(describeError(caught));
      return;
    }
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = setInterval(tick, TICK_MS);
    setPhaseBoth('listening');
  }, [tick]);

  const stop = useCallback(async () => {
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = null;
    setPhaseBoth('off');
    setLevel(-160);
    await Speech.stop().catch(() => undefined);
    try {
      if (recorderRef.current.getStatus().isRecording) await recorderRef.current.stop();
    } catch {
      // Already stopped
    }
  }, []);

  const sendText = useCallback(async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || phaseRef.current !== 'off') return false;
    const { backendUrl, languageA, languageB } = settingsRef.current;
    setPhaseBoth('processing');
    try {
      const turn = await translateText(backendUrl, trimmed, languageA, languageB);
      setError(null);
      await deliver({ ...turn, original: trimmed });
      return true;
    } catch (caught) {
      setError(describeError(caught));
      resumeListening();
      return false;
    }
  }, [deliver, resumeListening]);

  /** Speaks an earlier translation again. Not available while the phone is recording or translating. */
  const replay = useCallback(async (message: ConversationMessage) => {
    if (phaseRef.current === 'recording' || phaseRef.current === 'processing') return; // Busy with the current turn
    setError(null);
    await Speech.stop().catch(() => undefined); // Clear any queued utterance so this one starts immediately
    await speak(message.translation, speechTagFor(message.toLanguage));
  }, [speak]);

  const clear = useCallback(() => setMessages([]), []);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      Speech.stop().catch(() => undefined);
      if (recorderRef.current.getStatus().isRecording) void recorderRef.current.stop().catch(() => undefined);
    };
  }, []);

  return { phase, level, messages, error, start, stop, sendText, clear, replay };
}
