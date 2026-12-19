import { isRecord } from './validators.ts'; // Validate untrusted response objects
import type { ExperimentConfig } from '../../types/experiment.ts'; // Reuse experiment settings

export type LiveResult = { metrics: Record<string, unknown>; audioUrl?: string; warning?: string }; // Keep measured values separate from stored messages
const base = '/backend-api/api/v1'; // Use the existing same-origin proxy
async function checkedFetch(path: string, init: RequestInit) {
  const response = await fetch(base + path, { ...init, cache: 'no-store', redirect: 'error', signal: AbortSignal.timeout(600000) }); // Bound the entire request
  if (!response.ok) throw new Error(`Backend HTTP ${response.status}: ${(await response.text()).slice(0, 500)}`); // Preserve useful failure details
  return response;
}
function metrics(value: unknown): Record<string, unknown> {
  if (!isRecord(value)) throw new Error('Missing performance measurements'); // Reject malformed telemetry
  return value;
}
export async function streamTurn(id: string, prompt: string, config: ExperimentConfig, onText: (text: string) => void): Promise<LiveResult> {
  const response = await checkedFetch(`/conversations/${encodeURIComponent(id)}/messages/stream`, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body: JSON.stringify({ prompt, temperature: config.temperature, max_tokens: config.max_tokens }) }); // Send actual inference settings
  if (!response.body || !response.headers.get('content-type')?.includes('text/event-stream')) throw new Error('Expected an event stream');
  const reader = response.body.getReader(); // Read incremental UTF-8 chunks
  const decoder = new TextDecoder();
  let buffer = '', text = ''; // Preserve partial event frames
  try {
    while (true) {
      const part = await reader.read();
      if (part.done) throw new Error('Stream ended without persistence confirmation');
      buffer += decoder.decode(part.value, { stream: true });
      let boundary: number;
      while ((boundary = buffer.indexOf('\n\n')) >= 0) {
        const frame = buffer.slice(0, boundary); buffer = buffer.slice(boundary + 2); // Extract one complete SSE frame
        const data = frame.split('\n').filter(line => line.startsWith('data:')).map(line => line.slice(5).trimStart()).join('\n');
        if (!data) continue;
        const event: unknown = JSON.parse(data);
        if (!isRecord(event)) throw new Error('Invalid stream event');
        if (event.event === 'error') throw new Error(String(event.message ?? 'Inference failed'));
        if (event.event === 'chunk') {
          if (typeof event.content !== 'string') throw new Error('Invalid text chunk');
          text += event.content; onText(text); // Display provisional text only
        }
        if (event.event === 'done') {
          if (event.success !== true || event.persisted !== true || event.conversation_id !== id || event.response !== text) throw new Error('Invalid persistence confirmation');
          // Try TTS so the reply auto-plays (non-fatal: a TTS failure does not break the turn)
          let audioUrl: string | undefined;
          try {
            const tts = await fetch(base + '/tts/synthesize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }), signal: AbortSignal.timeout(30000) });
            if (tts.ok) {
              const ttsData: unknown = await tts.json();
              if (isRecord(ttsData) && typeof ttsData.audio_url === 'string' && /^\/api\/v1\/tts\/audio\/[0-9a-f-]{36}$/i.test(ttsData.audio_url)) {
                audioUrl = '/backend-api' + ttsData.audio_url;
              }
            }
          } catch { /* TTS failure is non-fatal */ }
          return { metrics: metrics(event.metrics), audioUrl };
        }
      }
    }
  } finally { await reader.cancel().catch(() => undefined); reader.releaseLock(); } // Release stream resources
}
export async function spokenTurn(id: string, file: File, config: ExperimentConfig): Promise<LiveResult> {
  const body = new FormData(); // Let the browser set the multipart boundary
  body.append('file', file);
  if (config.language !== 'auto') body.append('language', config.language);
  for (const key of ['word_timestamps', 'temperature', 'max_tokens', 'speed', 'volume'] as const) body.append(key, String(config[key]));
  const response = await checkedFetch(`/voice/conversations/${encodeURIComponent(id)}/spoken-messages`, { method: 'POST', body });
  const data: unknown = await response.json();
  if (!isRecord(data) || data.success !== true || data.conversation_id !== id || typeof data.audio_available !== 'boolean') throw new Error('Invalid spoken response');
  const result: LiveResult = { metrics: metrics(data.metrics) };
  if (data.audio_available) {
    if (!isRecord(data.tts) || typeof data.tts.audio_url !== 'string' || !/^\/api\/v1\/tts\/audio\/[0-9a-f-]{36}$/i.test(data.tts.audio_url)) throw new Error('Invalid audio URL');
    result.audioUrl = '/backend-api' + data.tts.audio_url; // Restrict playback to the backend audio endpoint
  } else result.warning = String(data.tts_error ?? 'Speech synthesis unavailable; text was saved.');
  return result;
}
