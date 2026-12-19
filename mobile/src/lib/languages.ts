// Languages the interpreter can handle end to end: Whisper recognition and translation.
// Indic languages use Sarvam-Translate; Chinese uses the general chat model (qwen2.5:3b).
// TTS is English-only (Piper), so translated output will not be spoken aloud for Indic / Chinese.
export type LanguageOption = { code: string; name: string; speechTag: string };

export const LANGUAGES: LanguageOption[] = [
  { code: 'en', name: 'English', speechTag: 'en-US' },
  { code: 'hi', name: 'Hindi', speechTag: 'hi-IN' },
  { code: 'zh', name: 'Chinese', speechTag: 'zh-CN' },
  { code: 'ur', name: 'Urdu', speechTag: 'ur-PK' },
  { code: 'mr', name: 'Marathi', speechTag: 'mr-IN' },
  { code: 'bn', name: 'Bengali', speechTag: 'bn-IN' },
  { code: 'ta', name: 'Tamil', speechTag: 'ta-IN' },
  { code: 'te', name: 'Telugu', speechTag: 'te-IN' },
  { code: 'gu', name: 'Gujarati', speechTag: 'gu-IN' },
  { code: 'pa', name: 'Punjabi', speechTag: 'pa-IN' },
  { code: 'kn', name: 'Kannada', speechTag: 'kn-IN' },
  { code: 'ml', name: 'Malayalam', speechTag: 'ml-IN' },
];

export function languageName(code: string): string {
  return LANGUAGES.find((language) => language.code === code)?.name ?? code;
}

export function speechTagFor(code: string): string {
  return LANGUAGES.find((language) => language.code === code)?.speechTag ?? code;
}
