
export const APP_CONFIG = {
    name: "VoxEval AI", // Define the application name

    version: "0.1.0", // Define the current application version

    description: "Speech Intelligence Research Laboratory", // Define the application subtitle

    apiBaseUrl:
      process.env.NEXT_PUBLIC_API_BASE_URL ??
      "http://127.0.0.1:8000", // Define the local backend address

    defaultModel: "qwen2.5:3b", // Define the default conversational LLM

    defaultASRModel: "base", // Define the default Whisper model

    defaultTTSVoice: "en_US-lessac-medium", // Define the default Piper voice

    defaultTemperature: 0.3, // Define the default LLM creativity

    defaultMaxTokens: 128, // Define the default response token limit

    defaultSpeechSpeed: 1.0, // Define the default speech playback generation speed

    defaultSpeechVolume: 1.0, // Define the default synthesis volume

    maxAudioUploadMB: 25, // Define the backend audio upload limit

    maxAudioDurationSeconds: 300, // Define the backend audio duration limit
  } as const; // Preserve configuration values as readonly literal types
