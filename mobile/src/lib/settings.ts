import AsyncStorage from '@react-native-async-storage/async-storage';
import { useEffect, useState } from 'react';

import { LANGUAGES } from './languages';

export type Settings = {
  backendUrl: string; // Base URL of the FastAPI backend on the same network, e.g. http://192.168.1.20:8157
  languageA: string; // First speaker's language code (backend code, e.g. "en")
  languageB: string; // Second speaker's language code
};

export const DEFAULT_SETTINGS: Settings = {
  backendUrl: 'http://192.168.1.100:8157',
  languageA: 'en',
  languageB: 'hi',
};

const STORAGE_KEY = 'voxeval.research.settings.v1';
type Listener = (settings: Settings) => void;
const listeners = new Set<Listener>();

export async function loadSettings(): Promise<Settings> {
  try {
    const raw = await AsyncStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_SETTINGS;
    const stored = { ...DEFAULT_SETTINGS, ...(JSON.parse(raw) as Partial<Settings>) };
    const supported = new Set(LANGUAGES.map((language) => language.code));
    // Languages removed from the list (e.g. Arabic) fall back to the defaults instead of breaking the pair
    if (!supported.has(stored.languageA)) stored.languageA = DEFAULT_SETTINGS.languageA;
    if (!supported.has(stored.languageB)) stored.languageB = DEFAULT_SETTINGS.languageB;
    return stored;
  } catch {
    return DEFAULT_SETTINGS; // Corrupt storage must not block the app
  }
}

export async function saveSettings(settings: Settings): Promise<void> {
  await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  listeners.forEach((listener) => listener(settings)); // Keep every mounted screen in step
}

/** Accepts http(s)://host[:port] only; rejects paths, credentials and whitespace. */
export function normalizeBackendUrl(raw: string): string {
  const trimmed = raw.trim().replace(/\/+$/, '');
  if (!/^https?:\/\/[A-Za-z0-9.-]+(:\d{1,5})?$/.test(trimmed)) {
    throw new Error('Enter a backend address such as http://192.168.1.20:8157');
  }
  return trimmed;
}

export function useSettings(): [Settings, (next: Settings) => Promise<void>] {
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);
  useEffect(() => {
    let active = true;
    loadSettings().then((loaded) => active && setSettings(loaded));
    listeners.add(setSettings);
    return () => {
      active = false;
      listeners.delete(setSettings);
    };
  }, []);
  return [settings, saveSettings];
}
