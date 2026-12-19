import * as FileSystem from 'expo-file-system/legacy';

import { normalizeBackendUrl } from './settings';

// AI Conversation Studio: talk to local AI models by text or speech, hear replies, and evaluate answers.
// Endpoints mirror the web frontend's conversation workspace and the backend's evaluation and TTS routes.

export type InstalledModel = { name: string };

export type StudioConversation = { id: string; model: string };

export type StudioTurn = { response: string; model: string };

export type SpeechResult = { transcript: string; speech_detected: boolean; language: string | null; language_probability: number | null };

export type JudgeScores = Record<string, { score: number; reason: string }>;

export type EvaluationReport = {
  judge: { model: string; scores: JudgeScores } | null;
  judge_error: string | null;
  grounding: { unsupported_tokens: number; checked_tokens: number } | null;
};

const REQUEST_TIMEOUT_MS = 180_000; // Local models on CPU can take minutes for long answers

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(url, { ...init, signal: controller.signal });
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = body && typeof body.detail === 'string' ? body.detail : `Backend returned HTTP ${response.status}.`;
      throw new Error(detail);
    }
    return body as T;
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') throw new Error('The model took too long to respond. Try a shorter question.');
    if (error instanceof Error && /fetch failed|network request failed|NoRouteToHost|Failed to connect/i.test(error.message)) {
      throw new Error(`Cannot reach ${new URL(url).origin}. Check the backend address in Settings.`);
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

export async function listModels(baseUrl: string): Promise<InstalledModel[]> {
  const data = await request<{ models: InstalledModel[] }>(`${normalizeBackendUrl(baseUrl)}/api/v1/models`);
  return data.models;
}

export function createConversation(baseUrl: string, title: string, model: string, systemPrompt?: string) {
  return request<StudioConversation>(`${normalizeBackendUrl(baseUrl)}/api/v1/conversations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, model, ...(systemPrompt ? { system_prompt: systemPrompt } : {}) }),
  });
}

export function sendPrompt(baseUrl: string, conversationId: string, prompt: string) {
  return request<StudioTurn>(`${normalizeBackendUrl(baseUrl)}/api/v1/conversations/${encodeURIComponent(conversationId)}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt }),
  });
}

/** Synthesizes speech and returns a playable URL. Piper voices are English; other languages may not be spoken. */
export async function speechUrl(baseUrl: string, text: string): Promise<string> {
  const base = normalizeBackendUrl(baseUrl);
  const data = await request<{ audio_id: string }>(`${base}/api/v1/tts/synthesize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: text.slice(0, 2000) }),
  });
  return `${base}/api/v1/tts/audio/${data.audio_id}`;
}

export async function transcribeAudio(baseUrl: string, fileUri: string): Promise<SpeechResult> {
  const audioBase64 = await FileSystem.readAsStringAsync(fileUri, { encoding: FileSystem.EncodingType.Base64 });
  return request<SpeechResult>(`${normalizeBackendUrl(baseUrl)}/api/v1/studio/speech-to-text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ audio_base64: audioBase64, file_extension: 'm4a' }),
  });
}

export function evaluateAnswer(baseUrl: string, question: string, answer: string) {
  return request<EvaluationReport>(`${normalizeBackendUrl(baseUrl)}/api/v1/evaluations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, answer, judge: true }),
  });
}
