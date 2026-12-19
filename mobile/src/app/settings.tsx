import { Ionicons } from '@expo/vector-icons';
import { useRef, useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { fetchHealth, type Health } from '../lib/api';
import { colors, glass } from '../lib/appearance';
import { LANGUAGES, languageName } from '../lib/languages';
import { useResponsive } from '../lib/responsive';
import { normalizeBackendUrl, type Settings, useSettings } from '../lib/settings';

type Speaker = 'languageA' | 'languageB';

export default function SettingsScreen() {
  const { size, contentWidth } = useResponsive();
  const [saved, save] = useSettings();
  const [changes, setChanges] = useState<Partial<Settings>>({});
  const draft = { ...saved, ...changes };
  const [speaker, setSpeaker] = useState<Speaker | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [checking, setChecking] = useState(false);
  const [saving, setSaving] = useState(false);
  const [connectionError, setConnectionError] = useState('');
  const [notice, setNotice] = useState('');
  const request = useRef(0);

  function edit(change: Partial<Settings>) {
    if (change.backendUrl !== undefined) {
      request.current += 1;
      setChecking(false);
      setConnectionError('');
      setHealth(null);
    }
    setChanges(previous => ({ ...previous, ...change }));
    setNotice('');
  }

  async function onSave() {
    if (saving) return;
    setSaving(true);
    try {
      if (draft.languageA === draft.languageB) throw new Error('Choose two different languages.');
      await save({ ...draft, backendUrl: normalizeBackendUrl(draft.backendUrl) });
      setChanges({});
      setSpeaker(null);
      setNotice('Settings saved');
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Could not save settings.');
    } finally { setSaving(false); }
  }

  async function onTest() {
    const attempt = ++request.current;
    setChecking(true);
    setConnectionError('');
    setHealth(null);
    try {
      const status = await fetchHealth(draft.backendUrl);
      if (request.current === attempt) setHealth(status);
    } catch (error) {
      if (request.current === attempt) setConnectionError(error instanceof Error ? error.message : 'Connection failed.');
    } finally {
      if (request.current === attempt) setChecking(false);
    }
  }

  return (
    <KeyboardAvoidingView style={glass.screen} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled" keyboardDismissMode="interactive">
        <View style={{ width: '100%', maxWidth: contentWidth, gap: size(16) }}>
          <View style={glass.card}>
            <View style={styles.row}>
              <Ionicons name="language-outline" size={24} color={colors.brand} />
              <Text style={[glass.title, { fontSize: size(21) }]}>Languages</Text>
            </View>
            {(['languageA', 'languageB'] as const).map(side => {
              const label = side === 'languageA' ? 'Speaker A' : 'Speaker B';
              return (
                <View key={side}>
                  <Pressable onPress={() => setSpeaker(speaker === side ? null : side)} accessibilityRole="button"
                    disabled={saving} accessibilityState={{ expanded: speaker === side }} style={[styles.row, styles.choice]}>
                    <Text style={styles.label}>{label}</Text>
                    <Text style={styles.language}>{languageName(draft[side])}</Text>
                    <Ionicons name={speaker === side ? 'chevron-up' : 'chevron-down'} size={17} color={colors.brand} />
                  </Pressable>
                  {speaker === side && <View style={styles.chips}>
                    {LANGUAGES.map(language => {
                      const selected = draft[side] === language.code;
                      return (
                        <Pressable key={language.code} accessibilityRole="button" accessibilityState={{ selected }}
                          accessibilityLabel={label + ' ' + language.name} disabled={saving}
                          onPress={() => { edit({ [side]: language.code }); setSpeaker(null); }}
                          style={[styles.chip, selected && styles.active]}>
                          <Text style={{ color: selected ? 'white' : colors.ink }}>{language.name}</Text>
                        </Pressable>
                      );
                    })}
                  </View>}
                </View>
              );
            })}
          </View>
          <View style={glass.card}>
            <View style={styles.row}>
              <Ionicons name="server-outline" size={22} color={colors.brand} />
              <Text style={[glass.title, { fontSize: size(21) }]}>Local server</Text>
            </View>
            <Text style={styles.hint}>Enter your computer’s address on the same Wi-Fi network. This server has no sign-in, so only use a trusted network.</Text>
            <TextInput style={[glass.field, { fontSize: size(16) }]} value={draft.backendUrl}
              onChangeText={backendUrl => edit({ backendUrl })} editable={!saving}
              autoCapitalize="none" autoCorrect={false} keyboardType="url"
              placeholder="http://192.168.1.5:8157" placeholderTextColor={colors.secondary} accessibilityLabel="Backend address" />
            <Pressable onPress={onTest} disabled={checking || saving} accessibilityRole="button"
              style={({ pressed }) => [styles.row, styles.test, { opacity: pressed || checking ? 0.65 : 1 }]}>
              <Ionicons name="pulse" size={21} color={colors.brand} />
              <Text style={styles.testLabel}>{checking ? 'Checking…' : 'Test connection'}</Text>
            </Pressable>
            {connectionError ? <Text accessibilityRole="alert" style={glass.error}>{connectionError}</Text> : null}
            {health && <View style={{ gap: 5 }} accessibilityLiveRegion="polite">
              <Text style={{ fontWeight: '600', color: health.ollama === 'connected' ? colors.success : colors.danger }}>
                {health.ollama === 'connected' ? 'Server and Ollama connected' : 'Server connected. Start Ollama and try again.'}
              </Text>
              <Text selectable style={styles.hint}>Interpreter · {health.translation_model}{'\n'}Studio · {health.default_model}</Text>
            </View>}
          </View>
          <Pressable onPress={onSave} disabled={saving} accessibilityRole="button"
            style={({ pressed }) => [glass.action, { opacity: pressed || saving ? 0.75 : 1 }]}>
            <Ionicons name="checkmark-circle-outline" size={22} color="white" />
            <Text style={{ fontSize: size(17), color: 'white', fontWeight: '600' }}>{saving ? 'Saving…' : 'Save settings'}</Text>
          </Pressable>
          {notice ? <Text accessibilityLiveRegion="polite" style={notice === 'Settings saved' ? styles.success : glass.error}>{notice}</Text> : null}
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  content: { flexGrow: 1, alignItems: 'center', padding: 16, paddingBottom: 34 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  label: { color: colors.ink, fontWeight: '500', fontSize: 16 },
  choice: { borderTopColor: colors.border, borderTopWidth: 1, minHeight: 48, paddingTop: 7 },
  language: { flex: 1, textAlign: 'right', color: colors.brand, fontWeight: '600', fontSize: 16 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 7, marginTop: 8 },
  chip: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 14, backgroundColor: '#EFF2FF', borderRadius: 22 },
  active: { backgroundColor: colors.brand, backgroundImage: glass.action.backgroundImage },
  hint: { fontSize: 15, lineHeight: 22, color: colors.secondary },
  test: { backgroundColor: '#E9EEFF', borderRadius: 16, minHeight: 46, justifyContent: 'center' },
  testLabel: { fontSize: 16, fontWeight: '600', color: colors.brand },
  success: { textAlign: 'center', color: colors.success, fontWeight: '600' },
});
