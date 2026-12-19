import { Ionicons } from '@expo/vector-icons';
import { useEffect, useRef, useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, type ScrollViewInstance, StyleSheet, Text, TextInput, View } from 'react-native';

import { colors, glass } from '../lib/appearance';
import { languageName } from '../lib/languages';
import { useResponsive } from '../lib/responsive';
import { useSettings } from '../lib/settings';
import { type Phase, useInterpreter } from '../lib/useInterpreter';

const labels: Record<Phase, string> = {
  off: 'Ready to translate',
  listening: 'Listening…',
  recording: 'Hearing you…',
  processing: 'Translating…',
  speaking: 'Speaking…',
};

const bars = [14, 31, 51, 34, 65, 41, 22, 34, 13];

export default function InterpreterScreen() {
  const { size, contentWidth } = useResponsive();
  const [settings, saveSettings] = useSettings();
  const { phase, level, messages, error, start, stop, sendText, clear, replay } = useInterpreter(settings);
  const [typed, setTyped] = useState('');
  const [starting, setStarting] = useState(false);
  const [swapError, setSwapError] = useState('');
  const scrollRef = useRef<ScrollViewInstance>(null);
  const active = phase !== 'off';
  const meter = Math.max(0, Math.min(1, (level + 60) / 60));
  const canSend = !active && !starting && typed.trim().length > 0;
  const hasTurns = messages.length > 0;

  useEffect(() => {
    const timer = setTimeout(() => scrollRef.current?.scrollToEnd({ animated: true }), 130);
    return () => clearTimeout(timer);
  }, [messages.length, error, swapError]);

  async function swapLanguages() {
    if (active || starting) return;
    setSwapError('');
    try {
      await saveSettings({ ...settings, languageA: settings.languageB, languageB: settings.languageA });
    } catch {
      setSwapError('Could not save the language change. Try again.');
    }
  }

  async function toggle() {
    if (starting) return;
    setStarting(true);
    try { await (active ? stop() : start()); }
    finally { setStarting(false); }
  }

  async function submitTyped() {
    if (canSend && await sendText(typed)) setTyped(current => current === typed ? '' : current);
  }

  return (
    <KeyboardAvoidingView style={glass.screen} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <ScrollView ref={scrollRef} style={styles.flex} contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled" keyboardDismissMode="interactive">
        <View style={[styles.column, { maxWidth: contentWidth, gap: size(16) }]}>
          <View style={[glass.card, styles.languageRow]}>
            <View style={styles.flex}>
              <Text style={glass.caption}>Speaker A</Text>
              <Text style={[glass.title, { fontSize: size(18) }]}>{languageName(settings.languageA)}</Text>
            </View>
            <Pressable onPress={swapLanguages} disabled={active || starting}
              accessibilityRole="button" accessibilityLabel="Swap languages"
              style={({ pressed }) => [styles.swap, { opacity: active || pressed ? 0.5 : 1 }]}>
              <Ionicons name="swap-horizontal" size={24} color={colors.brand} />
            </Pressable>
            <View style={styles.flex}>
              <Text style={[glass.caption, styles.right]}>Speaker B</Text>
              <Text style={[glass.title, styles.right, { fontSize: size(18) }]}>{languageName(settings.languageB)}</Text>
            </View>
          </View>
          {!hasTurns && <View style={styles.intro}>
            <View style={[styles.orb, { width: size(122), height: size(122) }]} accessible={false}>
              {bars.map((height, i) => <View key={i} style={[styles.bar, {
                height: size(height * (active ? 0.55 + meter : 1)),
              }]} />)}
            </View>
            <Text accessibilityLiveRegion="polite" style={[glass.title, { fontSize: size(24), textAlign: 'center' }]}>{labels[phase]}</Text>
            <Text style={[styles.hint, { fontSize: size(15) }]}>Place your phone between you and take turns speaking, or type a sentence below.</Text>
          </View>}
          {hasTurns && <View style={styles.historyHeading}>
            <Text style={[glass.title, { fontSize: size(18) }]}>Translations</Text>
            <Pressable onPress={clear} accessibilityRole="button" accessibilityLabel="Clear conversation" style={styles.clear}>
              <Text style={styles.link}>Clear</Text>
            </Pressable>
          </View>}
          {messages.map(item => (
            <View key={item.id} style={glass.card}>
              <Text style={glass.caption}>{languageName(item.fromLanguage)} → {languageName(item.toLanguage)}</Text>
              <Text selectable style={[styles.original, { fontSize: size(16) }]}>{item.original}</Text>
              <Text selectable style={[glass.title, { fontSize: size(21) }]}>{item.translation}</Text>
              <Pressable onPress={() => void replay(item)} disabled={phase === 'recording' || phase === 'processing'}
                accessibilityRole="button" accessibilityLabel="Play translation again" style={styles.replay}>
                <Ionicons name="volume-high" size={20} color={colors.brand} />
                <Text style={styles.link}>Play again</Text>
              </Pressable>
            </View>
          ))}
          {error || swapError ? <Text accessibilityRole="alert" style={glass.error}>{swapError || error}</Text> : null}
        </View>
      </ScrollView>
      <View style={[styles.dock, { maxWidth: contentWidth }]}>
        {active && <View style={styles.level} accessibilityLabel="Input level">
          <View style={[styles.fill, { width: `${Math.round(meter * 100)}%` }]} />
        </View>}
        {active && hasTurns && <Text style={styles.hint} accessibilityLiveRegion="polite">{labels[phase]}</Text>}
        {!active && <View style={styles.typed}>
          <TextInput value={typed} onChangeText={setTyped} multiline accessibilityLabel="Type a sentence to translate"
            placeholder="Type to translate…" placeholderTextColor={colors.secondary}
            style={[styles.input, { fontSize: size(16) }]} />
          <Pressable onPress={submitTyped} disabled={!canSend} accessibilityRole="button" accessibilityLabel="Translate typed text"
            style={({ pressed }) => [glass.action, styles.send, { opacity: !canSend ? 0.5 : pressed ? 0.7 : 1 }]}>
            <Ionicons name="arrow-up" size={24} color="white" />
          </Pressable>
        </View>}
        <Pressable onPress={toggle} disabled={starting} accessibilityRole="button"
          accessibilityLabel={active ? 'Stop conversation' : 'Start conversation'}
          style={({ pressed }) => [glass.action, active && styles.stop, { paddingVertical: size(14), opacity: starting || pressed ? 0.7 : 1 }]}>
          <Ionicons name={active ? 'stop-circle' : 'mic'} size={size(23)} color="white" />
          <Text style={[styles.actionText, { fontSize: size(17) }]}>{active ? 'Stop conversation' : 'Start conversation'}</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: { flexGrow: 1, alignItems: 'center', padding: 16 },
  column: { flexGrow: 1, width: '100%' },
  languageRow: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingHorizontal: 15 },
  right: { textAlign: 'right' },
  swap: { width: 44, height: 44, backgroundColor: '#EBEFFF', borderRadius: 22, alignItems: 'center', justifyContent: 'center' },
  intro: { flexGrow: 1, alignItems: 'center', justifyContent: 'center', gap: 12, paddingVertical: 8 },
  orb: { backgroundColor: '#5950E3', backgroundImage: 'linear-gradient(148deg, #B8FBFF, #49B3F9, #5044EB, #DB8BFA, #FDDBFF)',
    borderRadius: 160, borderWidth: 3, borderColor: '#FFFFFF99', boxShadow: '0 12px 32px rgba(88, 70, 210, 0.25)',
    marginBottom: 8, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: '3%' },
  bar: { width: '4%', borderRadius: 16, backgroundColor: 'white' },
  hint: { color: colors.secondary, maxWidth: 310, textAlign: 'center', alignSelf: 'center' },
  historyHeading: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  original: { color: colors.secondary },
  replay: { flexDirection: 'row', gap: 7, alignItems: 'center', alignSelf: 'flex-start', minHeight: 44 },
  link: { fontSize: 15, fontWeight: '600', color: colors.brand },
  clear: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 10 },
  dock: { alignSelf: 'center', width: '100%', paddingHorizontal: 16, paddingVertical: 12, gap: 12 },
  level: { height: 6, backgroundColor: '#CFD8F3', borderRadius: 12, overflow: 'hidden' },
  fill: { backgroundColor: colors.brand, height: 6 },
  typed: { padding: 6, paddingLeft: 17, gap: 9, flexDirection: 'row', alignItems: 'center', borderRadius: 24, backgroundColor: colors.paper, borderWidth: 1, borderColor: 'white' },
  input: { flex: 1, maxHeight: 105, minHeight: 42, color: colors.ink },
  send: { width: 44, minHeight: 44, borderRadius: 22, paddingHorizontal: 0 },
  stop: { backgroundColor: colors.danger, backgroundImage: 'linear-gradient(120deg, #D63B63, #B92539)' },
  actionText: { color: '#fff', fontWeight: '700' },
});
