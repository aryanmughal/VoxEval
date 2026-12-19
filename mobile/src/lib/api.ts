import * as FileSystem from 'expo-file-system/legacy';

import { normalizeBackendUrl } from './settings';

export type Health = {
  status: 'healthy' | 'degraded';
  backend: string;
  ollama: 'connected' | 'unavailable';
  default_model: string;
  translation_model: string;
};

export type TranslationTurn = {
  original?: string;
  transcript?: string;
  detected_language?: string;
  translation: string;
  source_language: string;
  target_language: string;
  limitation?: string;
};

const TIMEOUT_MS = 90_000; // Speech recognition plus local LLM translation can take a while on CPU

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(url, { ...init, signal: controller.signal });
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = body && typeof body.detail === 'string' ? body.detail : `Backend returned HTTP ${response.status}.`;
      throw new Error(detail);
    }
    return body as T;
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      throw new Error('The backend took too long to respond.');
    }
    const networkFailure = error instanceof TypeError || (error instanceof Error && /fetch failed|network request failed|NoRouteToHost|Unable to resolve host|Failed to connect/i.test(error.message));
    if (networkFailure) {
      throw new Error(`Cannot reach ${new URL(url).origin}. Set the computer's Wi-Fi address in Settings, and make sure the phone and computer share the same network.`);
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchHealth(baseUrl: string): Promise<Health> {
  const base = normalizeBackendUrl(baseUrl);
  // /health answers 503 with a JSON body when Ollama is down; that body is still useful status
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8_000);
  try {
    const response = await fetch(`${base}/health`, { signal: controller.signal });
    const body = (await response.json().catch(() => null)) as Partial<Health> | null;
    const healthy = response.status === 200 && body?.status === 'healthy' && body.ollama === 'connected';
    const degraded = response.status === 503 && body?.status === 'degraded' && body.ollama === 'unavailable';
    if (!body || (!healthy && !degraded) || body.backend !== 'running' ||
        typeof body.default_model !== 'string' || typeof body.translation_model !== 'string') {
      throw new Error('This address did not return a valid VoxEval status. Check the server and port.');
    }
    return body as Health;
  } catch (error) {
    if (controller.signal.aborted) throw new Error('Connection timed out. Check your Wi-Fi and try again.');
    if (error instanceof TypeError) throw new Error('Cannot reach the server. Check the address and make sure both devices are on the same Wi-Fi.');
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

export function translateText(baseUrl: string, text: string, languageA: string, languageB: string) {
  return request<TranslationTurn>(`${normalizeBackendUrl(baseUrl)}/api/v1/translate/text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language_a: languageA, language_b: languageB }),
  });
}

export async function translateSpeech(baseUrl: string, fileUri: string, languageA: string, languageB: string) {
  // Audio travels as base64 inside JSON. React Native's multipart FormData fails on some Android builds
  // ("Unsupported FormDataPart implementation"), so the multipart route is not used by the app.
  const audioBase64 = await FileSystem.readAsStringAsync(fileUri, { encoding: FileSystem.EncodingType.Base64 });
  return request<TranslationTurn>(`${normalizeBackendUrl(baseUrl)}/api/v1/translate/speech-base64`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ audio_base64: audioBase64, file_extension: 'm4a', language_a: languageA, language_b: languageB }),
  });
}
