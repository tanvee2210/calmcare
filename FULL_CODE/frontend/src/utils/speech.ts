// CalmCare Speech Utilities: Robust Multilingual TTS & STT Voice Selection
// Specifically designed for Indian multilingual environments: te-IN, hi-IN, ta-IN, mr-IN, kn-IN, bn-IN, en-IN

/**
 * Pre-processes and sanitizes text for clean, natural speech synthesis:
 * - Strips Markdown markers (**, *, __, backticks, headings, strikethrough).
 * - Removes HTML tags, emojis, and decorative symbols.
 * - Converts bullet points and numbered lists into natural spoken sentences.
 * - Converts medical abbreviations (mg, ml, tabs, OD, BD, SOS) into spoken forms.
 * - Eliminates unwanted pauses and prevents TTS from reading asterisks aloud.
 */
export const cleanTextForSpeech = (rawText: string, lang: string = 'en'): string => {
  if (!rawText) return '';

  let text = rawText;

  // 1. Remove HTML tags
  text = text.replace(/<[^>]*>/g, ' ');

  // 2. Remove markdown images and links: ![alt](url) -> '' and [text](url) -> text
  text = text.replace(/!\[[^\]]*\]\([^)]*\)/g, ' ');
  text = text.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1');

  // 3. Remove code blocks and inline code
  text = text.replace(/```[\s\S]*?```/g, ' ');
  text = text.replace(/`([^`]+)`/g, '$1');

  // 4. Remove Markdown bold, italics, strikethrough: **bold** or __bold__ or *italic*
  text = text.replace(/\*\*([^*]+)\*\*/g, '$1');
  text = text.replace(/__([^_]+)__/g, '$1');
  text = text.replace(/\*([^*]+)\*/g, '$1');
  text = text.replace(/_([^_]+)_/g, '$1');
  text = text.replace(/~~([^~]+)~~/g, '$1');
  // Stray asterisks or formatting tokens
  text = text.replace(/[*_~`]/g, ' ');

  // 5. Remove Markdown headings (# Heading -> Heading.)
  text = text.replace(/^#{1,6}\s+(.*)$/gm, '$1. ');

  // 6. Convert bullet points (- item, * item, • item, + item) to distinct sentences
  text = text.replace(/^\s*[-*+•▪►✓✔]\s+/gm, '. ');
  text = text.replace(/[\n\r]+\s*[-*+•▪►✓✔]\s+/g, '. ');

  // 7. Remove blockquotes (> quote -> quote)
  text = text.replace(/^\s*>\s+/gm, ' ');

  // 8. Convert list numbers (1. Take one tablet -> Take one tablet.)
  text = text.replace(/^\s*\d+\.\s+/gm, '');
  text = text.replace(/[\n\r]+\s*\d+\.\s+/g, '. ');

  // 9. Remove decorative symbols, brackets, and emojis
  text = text.replace(/[\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/gu, ' ');
  text = text.replace(/[\[\]{}|\\^~]/g, ' ');

  // 10. Medical abbreviation expansion for speech
  const isHindi = lang.startsWith('hi');
  if (isHindi) {
    text = text.replace(/\b(\d+)\s*mg\b/gi, '$1 मिलीग्राम');
    text = text.replace(/\b(\d+)\s*ml\b/gi, '$1 मिलीलीटर');
    text = text.replace(/\b(\d+)\s*tab(?:let)?s?\b/gi, '$1 गोली');
    text = text.replace(/&/g, ' और ');
  } else {
    text = text.replace(/\b(\d+)\s*mg\b/gi, '$1 milligrams');
    text = text.replace(/\b(\d+)\s*mcg\b/gi, '$1 micrograms');
    text = text.replace(/\b(\d+)\s*ml\b/gi, '$1 milliliters');
    text = text.replace(/\b(\d+)\s*tab(?:let)?s?\b/gi, '$1 tablets');
    text = text.replace(/\b(\d+)\s*cap(?:sule)?s?\b/gi, '$1 capsules');
    text = text.replace(/\bOD\b/g, 'once daily');
    text = text.replace(/\bBD\b|\bBID\b/g, 'twice daily');
    text = text.replace(/\bTDS\b|\bTID\b/g, 'three times daily');
    text = text.replace(/\bQID\b/g, 'four times daily');
    text = text.replace(/\bSOS\b/g, 'as needed for symptoms');
    text = text.replace(/\bHS\b/g, 'at bedtime');
    text = text.replace(/\bPO\b/g, 'by mouth');
    text = text.replace(/&/g, ' and ');
    text = text.replace(/\bw\//gi, 'with ');
    text = text.replace(/\bw\/o/gi, 'without ');
  }

  // 11. Normalize multiple spaces, periods, and clean up
  text = text.replace(/\s+/g, ' ');
  text = text.replace(/\.+/g, '.');
  text = text.replace(/\s+\./g, '.');
  text = text.replace(/\.([^\s])/g, '. $1');

  return text.trim();
};

export const detectTextLanguage = (text: string, fallbackLang: string = 'en'): string => {
  if (!text) return fallbackLang;
  // Check for Indic scripts in order of uniqueness
  if (/[\u0C00-\u0C7F]/.test(text)) return 'te'; // Telugu
  if (/[\u0B80-\u0BFF]/.test(text)) return 'ta'; // Tamil
  if (/[\u0C80-\u0CFF]/.test(text)) return 'kn'; // Kannada
  if (/[\u0980-\u09FF]/.test(text)) return 'bn'; // Bengali
  if (/[\u0900-\u097F]/.test(text)) {
    return fallbackLang === 'mr' ? 'mr' : 'hi'; // Devanagari (Hindi/Marathi)
  }
  return fallbackLang;
};

export const getSpeechLangCode = (lang: string): string => {
  switch (lang) {
    case 'hi': return 'hi-IN';
    case 'te': return 'te-IN';
    case 'ta': return 'ta-IN';
    case 'mr': return 'mr-IN';
    case 'kn': return 'kn-IN';
    case 'bn': return 'bn-IN';
    case 'en': return 'en-IN';
    default: return lang.includes('-') ? lang : `${lang}-IN`;
  }
};

// Cached voices and voice change listener
let cachedVoices: SpeechSynthesisVoice[] = [];
if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  cachedVoices = window.speechSynthesis.getVoices();
  window.speechSynthesis.onvoiceschanged = () => {
    cachedVoices = window.speechSynthesis.getVoices();
  };
}

/**
 * Accurately finds the best available voice in window.speechSynthesis matching the requested language.
 * Crucially: NEVER falls back to an English voice for Telugu, Hindi, or other Indian languages!
 * If no matching voice is installed, returning null allows Chromium's native engine to use utterance.lang.
 */
export const getSpeechVoice = (lang: string): SpeechSynthesisVoice | null => {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return null;
  const voices = cachedVoices.length > 0 ? cachedVoices : window.speechSynthesis.getVoices();
  if (!voices || voices.length === 0) return null;

  const targetTag = getSpeechLangCode(lang).toLowerCase();
  const baseLang = lang.split('-')[0].toLowerCase();

  // 1. Exact BCP-47 tag match (e.g. 'te-in' or 'te_in')
  let match = voices.find(v => {
    const vLang = v.lang.toLowerCase().replace('_', '-');
    return vLang === targetTag;
  });
  if (match) return match;

  // 2. Exact language prefix match (e.g. starts with 'te')
  match = voices.find(v => {
    const vLang = v.lang.toLowerCase().replace('_', '-');
    return vLang.startsWith(`${baseLang}-`) || vLang === baseLang;
  });
  if (match) return match;

  // 3. If English requested, prioritize Indian English or general English
  if (baseLang === 'en') {
    match = voices.find(v => v.lang.toLowerCase().includes('en-in') || v.lang.toLowerCase().startsWith('en'));
    if (match) return match;
    return voices.find(v => v.default) || voices[0] || null;
  }

  // 4. For non-English languages (Telugu, Hindi, etc.):
  // DO NOT return an English voice! Returning null allows browser native synthesizer to use utterance.lang
  return null;
};

// Global heartbeat timer to prevent Chrome from stalling on speech > 14 seconds
let chromeHeartbeatTimer: any = null;

const clearHeartbeat = () => {
  if (chromeHeartbeatTimer) {
    clearInterval(chromeHeartbeatTimer);
    chromeHeartbeatTimer = null;
  }
};

/**
 * Safely cancels all ongoing speech synthesis immediately.
 */
export const stopAllSpeech = (): void => {
  clearHeartbeat();
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
};

export interface SpeakOptions {
  rate?: number;
  pitch?: number;
  onStart?: () => void;
  onEnd?: () => void;
  onError?: (err: any) => void;
}

/**
 * High-reliability speech player that handles Chrome pause bugs, async voices,
 * language detection, and clean interruption.
 */
export const playSpeech = (
  text: string,
  preferredLang: string = 'en',
  options: SpeakOptions = {}
): SpeechSynthesisUtterance | null => {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text.trim()) {
    return null;
  }

  stopAllSpeech();

  // Un-pause if Chrome is in paused state
  if (window.speechSynthesis.paused) {
    window.speechSynthesis.resume();
  }

  // Clean text of all markdown markers, formatting tokens, and expand abbreviations
  const cleanedText = cleanTextForSpeech(text, preferredLang);
  if (!cleanedText) {
    return null;
  }

  // Detect language of the actual text
  const detectedLang = detectTextLanguage(cleanedText, preferredLang);
  const langCode = getSpeechLangCode(detectedLang);

  const utterance = new SpeechSynthesisUtterance(cleanedText);
  utterance.lang = langCode;
  utterance.rate = options.rate || 0.88;
  utterance.pitch = options.pitch || 1.0;

  const matchedVoice = getSpeechVoice(detectedLang);
  if (matchedVoice) {
    utterance.voice = matchedVoice;
  }

  utterance.onstart = () => {
    // Chrome heartbeat: periodically resume to prevent 15-second cutoff
    clearHeartbeat();
    chromeHeartbeatTimer = setInterval(() => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        if (window.speechSynthesis.speaking) {
          window.speechSynthesis.pause();
          window.speechSynthesis.resume();
        } else {
          clearHeartbeat();
        }
      }
    }, 10000);

    if (options.onStart) options.onStart();
  };

  utterance.onend = () => {
    clearHeartbeat();
    if (options.onEnd) options.onEnd();
  };

  utterance.onerror = (e) => {
    clearHeartbeat();
    console.warn('Speech synthesis event error:', e);
    if (options.onError) options.onError(e);
  };

  // Small timeout to allow Chrome speech engine queue to settle after cancel()
  setTimeout(() => {
    try {
      window.speechSynthesis.speak(utterance);
    } catch (err) {
      console.error('Failed to speak utterance:', err);
      clearHeartbeat();
      if (options.onError) options.onError(err);
    }
  }, 50);

  return utterance;
};
