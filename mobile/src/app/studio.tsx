import { Ionicons } from '@expo/vector-icons';
import { AudioModule, createAudioPlayer, RecordingPresets, setAudioModeAsync, useAudioRecorder, type AudioPlayer } from 'expo-audio';
import { useEffect, useRef, useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, type ScrollViewInstance, StyleSheet, Text, TextInput, View } from 'react-native';

import { colors, glass } from '../lib/appearance';
import { useResponsive } from '../lib/responsive';
import { useSettings } from '../lib/settings';
import {
  createConversation,
  evaluateAnswer,
  EvaluationReport,
  InstalledModel,
  listModels,
  sendPrompt,
  speechUrl,
  transcribeAudio,
} from '../lib/studio';

type Message = {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  evaluation?: EvaluationReport;
  evaluating?: boolean;
  modelName?: string;
};

const DIMENSION_LABELS: Record<string, string> = {
  relevance: 'Relevance',
  completeness: 'Completeness',
  coherence: 'Coherence',
  correctness: 'Correctness',
  groundedness: 'Groundedness',
};

let messageCounter = 0;
const nextId = () => `s${++messageCounter}`;

function errorText(error: unknown) {
  return error instanceof Error ? error.message : 'Unexpected error.';
}

export default function StudioScreen() {
  const [settings] = useSettings();
  return <StudioSession key={settings.backendUrl} backendUrl={settings.backendUrl} />;
}

// Model lists, recordings, and conversation IDs belong to one server.
function StudioSession({ backendUrl }: { backendUrl: string }) {
  const { size, contentWidth } = useResponsive();
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const playerRef = useRef<AudioPlayer | null>(null);
  const scrollRef = useRef<ScrollViewInstance>(null);

  const [models, setModels] = useState<InstalledModel[]>([]);
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [model, setModel] = useState<string | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [typed, setTyped] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    listModels(backendUrl)
      .then(installed => {
        if (!current) return;
        setModels(installed);
        const preferred = installed.find(m => m.name === 'qwen2.5:3b') ?? installed[0];
        setModel(preferred?.name ?? null);
      })
      .catch(caught => { if (current) setError(errorText(caught)); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [backendUrl, refresh]);

  useEffect(() => {
    const timer = setTimeout(() => scrollRef.current?.scrollToEnd({ animated: true }), 150);
    return () => clearTimeout(timer);
  }, [messages.length, busy]);

  useEffect(() => {
    return () => {
      playerRef.current?.release();
    };
  }, []);

  async function ensureConversation(selected: string) {
    if (conversationId) return conversationId;
    const created = await createConversation(
      backendUrl,
      'Studio conversation',
      selected,
      'You are a helpful, accurate and knowledgeable AI assistant. Always respond in the same language the user writes in — if asked in Hindi respond in Hindi, if asked in English respond in English. Provide factually accurate information and avoid making up facts.',
    );
    setConversationId(created.id);
    return created.id;
  }

  async function send(text: string) {
    const prompt = text.trim();
    if (!prompt || !model) return;
    setError(null);
    const sentId = nextId();
    setMessages(previous => [...previous, { id: sentId, role: 'user', text: prompt }]);
    setBusy('Thinking…');
    try {
      const id = await ensureConversation(model);
      const turn = await sendPrompt(backendUrl, id, prompt);
      setMessages((previous) => [...previous, { id: nextId(), role: 'assistant', text: turn.response, modelName: model }]);
      void speak(turn.response); // auto-play; errors handled inside speak()
    } catch (caught) {
      setMessages(previous => previous.filter(item => item.id !== sentId));
      setTyped(draft => draft || prompt);
      setError(errorText(caught) + ' Check your connection before retrying.');
    } finally {
      setBusy(null);
    }
  }

  async function toggleRecording() {
    setError(null);
    if (!recording) {
      setBusy('Starting microphone…');
      try {
        const permission = await AudioModule.requestRecordingPermissionsAsync();
        if (!permission.granted) {
          setError('Allow microphone access in device settings, or type a message below.');
          return;
        }
        await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
        await recorder.prepareToRecordAsync();
        recorder.record();
        setRecording(true);
      } catch (caught) {
        await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true }).catch(() => undefined);
        setError(errorText(caught));
      } finally { setBusy(null); }
      return;
    }
    setRecording(false);
    setBusy('Recognising speech…');
    try {
      await recorder.stop();
      const uri = recorder.uri;
      await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
      if (!uri) throw new Error('No recording was saved. Try again.');
      const result = await transcribeAudio(backendUrl, uri);
      setBusy(null);
      if (!result.speech_detected || !result.transcript) {
        setError('No speech detected. Speak closer to the microphone and try again.');
        return;
      }
      await send(result.transcript);
    } catch (caught) {
      setError(errorText(caught));
    } finally {
      setBusy(null);
    }
  }

  async function speak(text: string) {
    setError(null);
    try {
      const url = await speechUrl(backendUrl, text);
      await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
      playerRef.current?.release();
      const player = createAudioPlayer({ uri: url });
      playerRef.current = player;
      player.play();
    } catch (caught) {
      setError(errorText(caught));
    }
  }

  async function evaluate(message: Message, index: number) {
    const question = messages.slice(0, index).reverse().find((item) => item.role === 'user')?.text ?? '';
    setMessages((previous) => previous.map((item) => (item.id === message.id ? { ...item, evaluating: true } : item)));
    try {
      const report = await evaluateAnswer(backendUrl, question, message.text);
      setMessages((previous) => previous.map((item) => (item.id === message.id ? { ...item, evaluating: false, evaluation: report } : item)));
    } catch (caught) {
      setMessages((previous) => previous.map((item) => (item.id === message.id ? { ...item, evaluating: false } : item)));
      setError(errorText(caught));
    }
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setError(null);
  }

  function chooseModel(name: string) {
    if (name === model) return;
    setModel(name);
    setConversationId(null); // A conversation keeps the model it was created with
  }

  const canSend = !busy && !recording && typed.trim().length > 0 && !!model;

  return (
    <KeyboardAvoidingView style={glass.screen} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <ScrollView
        ref={scrollRef}
        style={styles.flex}
        contentContainerStyle={[styles.content, { padding: size(16) }]}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="interactive"
      >
        <View style={[styles.column, { maxWidth: contentWidth, gap: size(14) }]}>
          <View style={glass.card}>
            <View style={styles.top}>
              <View style={styles.avatar}><Ionicons name="sparkles" size={23} color="white" /></View>
              <View style={styles.flex}>
                <Text style={[glass.title, { fontSize: size(21) }]}>VoxEval AI</Text>
                <Text style={glass.caption}>Local conversation studio</Text>
              </View>
              <Pressable onPress={newConversation} disabled={!!busy || recording} accessibilityRole="button" accessibilityLabel="New conversation"
                style={({ pressed }) => [styles.newChat, { opacity: pressed ? 0.7 : 1 }]}>
                <Ionicons name="create-outline" size={23} color={colors.brand} />
              </Pressable>
            </View>
            <Text style={glass.caption}>Language model</Text>
          {loading ? <Text style={styles.hint}>Fetching installed models…</Text> : models.length === 0 ? (
            <View>
              <Text style={styles.hint}>No models available. Check your server in Settings.</Text>
              <Pressable accessibilityRole="button" onPress={() => { setError(null); setLoading(true); setRefresh(value => value + 1); }} style={styles.action}>
                <Ionicons name="refresh" size={18} color={colors.brand} />
                <Text style={styles.actionText}>Retry</Text>
              </Pressable>
            </View>
          ) : (
            <View style={[styles.chips, { gap: size(8) }]}>
              {models.map((item) => {
                const selected = item.name === model;
                return (
                  <Pressable
                    key={item.name}
                    onPress={() => chooseModel(item.name)}
                    disabled={!!busy || recording}
                    accessibilityRole="button"
                    accessibilityState={{ selected }}
                    style={({ pressed }) => [styles.chip, { borderRadius: size(18), paddingVertical: size(8), paddingHorizontal: size(12), opacity: pressed ? 0.7 : 1 }, selected && styles.chipActive]}
                  >
                    <Text style={[selected ? styles.chipTextActive : styles.chipText, { fontSize: size(16) }]}>{item.name}</Text>
                  </Pressable>
                );
              })}
            </View>
          )}

          </View>

          {error ? <Text style={[glass.error, { fontSize: size(17) }]} accessibilityRole="alert">{error}</Text> : null}
          {busy ? <Text style={[styles.status, { fontSize: size(18) }]} accessibilityLiveRegion="polite">{busy}</Text> : null}

          {!loading && model && messages.length === 0 ? (
            <View style={styles.welcome}>
              <Ionicons name="chatbubbles-outline" size={size(36)} color={colors.brand} />
              <Text style={[glass.title, { fontSize: size(22) }]}>How can I help?</Text>
              <Text style={[styles.hint, { textAlign: 'center' }]}>Ask a question by text or voice. Play a reply, then evaluate it.</Text>
            </View>
          ) : null}

          {messages.map((item, index) => (
            <View
              key={item.id}
              style={[
                glass.card, styles.bubble,
                item.role === 'user' ? styles.userBubble : styles.assistantBubble,
                { borderRadius: size(21), padding: size(15), gap: size(8) },
              ]}
            >
              <Text style={[styles.role, { fontSize: size(14) }]}>{item.role === 'user' ? 'You' : item.modelName ?? 'Assistant'}</Text>
              <Text style={[styles.text, { fontSize: size(17) }]} selectable>{item.text}</Text>
              {item.role === 'assistant' ? (
                <View style={[styles.actions, { gap: size(12) }]}>
                  <Pressable onPress={() => void speak(item.text)} accessibilityRole="button" accessibilityLabel="Play reply" style={({ pressed }) => [styles.action, { gap: size(6), opacity: pressed ? 0.6 : 1 }]}>
                    <Ionicons name="volume-high" size={size(22)} color={colors.brand} />
                    <Text style={[styles.actionText, { fontSize: size(17) }]}>Play</Text>
                  </Pressable>
                  <Pressable onPress={() => void evaluate(item, index)} disabled={!!item.evaluating} accessibilityRole="button" accessibilityLabel="Evaluate reply" style={({ pressed }) => [styles.action, { gap: size(6), opacity: item.evaluating || pressed ? 0.6 : 1 }]}>
                    <Ionicons name="analytics" size={size(22)} color={colors.brand} />
                    <Text style={[styles.actionText, { fontSize: size(17) }]}>{item.evaluating ? 'Evaluating…' : 'Evaluate'}</Text>
                  </Pressable>
                </View>
              ) : null}
              {item.evaluation ? (
                <View style={[styles.evaluation, { borderRadius: size(10), padding: size(10), gap: size(4) }]}>
                  {item.evaluation.judge ? (
                    Object.entries(item.evaluation.judge.scores).map(([dimension, value]) => (
                      <Text key={dimension} style={[styles.evalLine, { fontSize: size(16) }]}>
                        {DIMENSION_LABELS[dimension] ?? dimension}: {value.score} / 4
                      </Text>
                    ))
                  ) : (
                    <Text style={[styles.evalLine, { fontSize: size(16) }]}>{item.evaluation.judge_error ?? 'No judge score.'}</Text>
                  )}
                  {item.evaluation.grounding && item.evaluation.grounding.checked_tokens > 0 ? (
                    <Text style={[styles.evalNote, { fontSize: size(14) }]}>
                      Unsupported names or numbers: {item.evaluation.grounding.unsupported_tokens} of {item.evaluation.grounding.checked_tokens}
                    </Text>
                  ) : null}
                  <Text style={[styles.evalNote, { fontSize: size(14) }]}>Scores come from a local model judge and are not verified facts.</Text>
                </View>
              ) : null}
            </View>
          ))}

        </View>
      </ScrollView>

      {/* Fixed input footer — lives outside the ScrollView so it stays above the keyboard */}
      <View style={[styles.inputFooter, { padding: size(10), gap: size(8) }]}>
        <View style={[styles.inputRow, { gap: size(8) }]}>
          <TextInput
            style={[styles.input, { fontSize: size(17), minHeight: size(52), borderRadius: size(19), padding: size(13) }]}
            value={typed}
            onChangeText={setTyped}
            placeholder="Type a message"
            placeholderTextColor={colors.secondary}
            accessibilityLabel="Message to the AI model"
            editable={!recording && !busy}
            multiline
            textAlignVertical="top"
          />
          <Pressable
            onPress={() => {
              const text = typed;
              setTyped('');
              void send(text);
            }}
            disabled={!canSend}
            accessibilityRole="button"
            accessibilityLabel="Send message"
            style={({ pressed }) => [styles.round, { width: size(52), height: size(52), borderRadius: size(26), backgroundColor: colors.brand, backgroundImage: glass.action.backgroundImage, opacity: !canSend ? 0.4 : pressed ? 0.7 : 1 }]}
          >
            <Ionicons name="arrow-up" size={size(24)} color="#fff" />
          </Pressable>
          <Pressable
            onPress={() => void toggleRecording()}
            disabled={!!busy || !model}
            accessibilityRole="button"
            accessibilityLabel={recording ? 'Stop recording' : 'Start recording'}
            style={({ pressed }) => [styles.round, { width: size(52), height: size(52), borderRadius: size(26), backgroundColor: recording ? colors.danger : colors.ink, opacity: busy || !model ? 0.4 : pressed ? 0.7 : 1 }]}
          >
            <Ionicons name={recording ? 'stop' : 'mic'} size={size(24)} color="#fff" />
          </Pressable>
        </View>
        <Text style={[styles.evalNote, { fontSize: size(13), textAlign: 'center' }]}>{recording ? 'Recording… tap the red button to send.' : 'Tap the microphone to speak a message.'}</Text>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: { flexGrow: 1, alignItems: 'center' },
  column: { width: '100%', flexGrow: 1 },
  top: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingBottom: 12, borderBottomWidth: 1, borderBottomColor: colors.border },
  avatar: { ...glass.action, minHeight: 44, width: 44, paddingHorizontal: 0, borderRadius: 15 },
  newChat: { backgroundColor: '#EBEFFF', borderRadius: 22, height: 44, width: 44, alignItems: 'center', justifyContent: 'center' },
  welcome: { flexGrow: 1, gap: 10, justifyContent: 'center', alignItems: 'center', paddingVertical: 14, paddingHorizontal: 18 },
  hint: { fontSize: 16, color: colors.secondary, lineHeight: 23 },
  status: { color: colors.brand, fontWeight: '600' },
  chips: { flexDirection: 'row', flexWrap: 'wrap' },
  chip: { borderWidth: 1, borderColor: colors.border, backgroundColor: '#F6F8FF', minHeight: 44, maxWidth: '100%', justifyContent: 'center' },
  chipActive: { backgroundColor: colors.brand, backgroundImage: glass.action.backgroundImage, borderColor: colors.brand },
  chipText: { color: colors.ink },
  chipTextActive: { color: '#fff', fontWeight: '600' },
  bubble: { maxWidth: '94%' },
  userBubble: { backgroundColor: '#DCE6FF', alignSelf: 'flex-end' },
  assistantBubble: { alignSelf: 'flex-start' },
  role: { color: colors.secondary, fontWeight: '600' },
  text: { color: colors.ink },
  actions: { flexDirection: 'row', flexWrap: 'wrap' },
  action: { flexDirection: 'row', alignItems: 'center', minHeight: 44, gap: 6 },
  actionText: { color: colors.brand, fontWeight: '600' },
  evaluation: { backgroundColor: '#F1F4FF' },
  evalLine: { color: colors.ink },
  evalNote: { color: colors.secondary },
  inputFooter: { backgroundColor: colors.paper, borderTopWidth: 1, borderTopColor: 'white' },
  inputRow: { flexDirection: 'row', alignItems: 'flex-end', width: '100%', alignSelf: 'center', maxWidth: 720 },
  input: { ...glass.field, flex: 1, maxHeight: 150 },
  round: { alignItems: 'center', justifyContent: 'center' },
});
