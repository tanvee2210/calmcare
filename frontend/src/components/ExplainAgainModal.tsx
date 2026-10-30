import React, { useState, useRef, useEffect } from 'react';
import { Sparkles, Volume2, Square, Globe, Clock, FileText, CheckCircle2, X, RefreshCw, AlertCircle, RotateCcw } from 'lucide-react';
import { api } from '../utils/api';
import { t } from '../utils/i18n';
import { playSpeech, stopAllSpeech } from '../utils/speech';

interface ExplainAgainModalProps {
  isOpen: boolean;
  onClose: () => void;
  planId: string;
  itemId: string;
  itemName: string;
  currentLanguage: string;
}

export const ExplainAgainModal: React.FC<ExplainAgainModalProps> = ({
  isOpen,
  onClose,
  planId,
  itemId,
  itemName,
  currentLanguage,
}) => {
  const [selectedMode, setSelectedMode] = useState<'simpler' | 'slower' | 'language' | 'audio' | 'source'>('simpler');
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<any>(null);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [audioError, setAudioError] = useState<string | null>(null);

  // Client-side explanation cache to eliminate duplicate network requests and provide instant switching
  const cacheRef = useRef<Record<string, any>>({});
  const inFlightRef = useRef<string | null>(null);

  // Stop any ongoing speech when modal unmounts or opens
  useEffect(() => {
    return () => {
      stopAllSpeech();
    };
  }, []);

  if (!isOpen) return null;

  const handleFetchExplanation = async (mode: 'simpler' | 'slower' | 'language' | 'audio' | 'source') => {
    setSelectedMode(mode);
    setApiError(null);
    setAudioError(null);

    // Stop existing speech before switching mode
    stopAllSpeech();
    setIsSpeaking(false);

    const cacheKey = `${itemId}:${mode}:${currentLanguage}`;
    if (cacheRef.current[cacheKey]) {
      const cached = cacheRef.current[cacheKey];
      setResult(cached);
      if (mode === 'slower' || mode === 'audio') {
        speakText(cached.simplified_explanation, mode === 'slower' ? 0.70 : 0.85);
      }
      return;
    }

    // Avoid duplicate concurrent request for same item and mode
    if (inFlightRef.current === cacheKey) return;
    inFlightRef.current = cacheKey;

    setLoading(true);
    setResult(null);

    try {
      const data = await api.post<any>(
        `/api/careplan/${planId}/explain-again?item_id=${encodeURIComponent(itemId)}&mode=${mode}&language=${encodeURIComponent(currentLanguage)}`
      );
      cacheRef.current[cacheKey] = data;
      setResult(data);

      if (mode === 'slower' || mode === 'audio') {
        speakText(data.simplified_explanation, mode === 'slower' ? 0.70 : 0.85);
      }
    } catch (err: any) {
      console.error("Failed to explain again:", err);
      setApiError(err.message || "Failed to load explanation. Tap Retry to try again.");
    } finally {
      inFlightRef.current = null;
      setLoading(false);
    }
  };

  const speakText = (text: string, rate: number = 0.85) => {
    if (!text || !text.trim()) return;
    setAudioError(null);
    stopAllSpeech();

    const utterance = playSpeech(text, currentLanguage, {
      rate,
      onStart: () => setIsSpeaking(true),
      onEnd: () => setIsSpeaking(false),
      onError: (err) => {
        console.warn("Speech synthesis error:", err);
        setIsSpeaking(false);
        setAudioError("Audio playback paused. Tap Retry Audio to replay.");
      }
    });

    if (!utterance) {
      setAudioError("Speech synthesis unavailable on this device.");
    }
  };

  const handleClose = () => {
    stopAllSpeech();
    setIsSpeaking(false);
    setResult(null);
    setApiError(null);
    setAudioError(null);
    onClose();
  };

  const options = [
    {
      id: 'simpler' as const,
      label: t('explain_simpler', currentLanguage),
      desc: t('explain_simpler_desc', currentLanguage),
      icon: Sparkles,
      color: "text-emerald-700 bg-emerald-50 border-emerald-200"
    },
    {
      id: 'slower' as const,
      label: t('explain_slower', currentLanguage),
      desc: t('explain_slower_desc', currentLanguage),
      icon: Clock,
      color: "text-blue-700 bg-blue-50 border-blue-200"
    },
    {
      id: 'language' as const,
      label: t('explain_language', currentLanguage),
      desc: t('explain_language_desc', currentLanguage),
      icon: Globe,
      color: "text-purple-700 bg-purple-50 border-purple-200"
    },
    {
      id: 'audio' as const,
      label: t('explain_audio', currentLanguage),
      desc: t('explain_audio_desc', currentLanguage),
      icon: Volume2,
      color: "text-amber-700 bg-amber-50 border-amber-200"
    },
    {
      id: 'source' as const,
      label: t('explain_source', currentLanguage),
      desc: t('explain_source_desc', currentLanguage),
      icon: FileText,
      color: "text-slate-700 bg-slate-50 border-slate-200"
    }
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in" role="dialog" aria-modal="true" aria-labelledby="explain-modal-title">
      <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-2xl border border-slate-200 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between pb-4 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <div className="w-10 h-10 rounded-xl bg-teal-50 flex items-center justify-center text-teal-600">
              <RefreshCw className="w-5 h-5 animate-spin-reverse" />
            </div>
            <div>
              <h3 id="explain-modal-title" className="text-xl font-bold text-slate-900">
                {t('explain_modal_title', currentLanguage)}
              </h3>
              <p className="text-xs text-slate-500 font-medium">
                {itemName}
              </p>
            </div>
          </div>
          <button
            onClick={handleClose}
            className="p-2 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition-colors"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <p className="text-sm text-slate-600 mt-3 mb-4">
          {t('explain_modal_subtitle', currentLanguage)}
        </p>

        {/* 5 Explicit User Options */}
        <div className="space-y-2">
          {options.map(opt => {
            const Icon = opt.icon;
            const isSelected = selectedMode === opt.id;
            return (
              <button
                key={opt.id}
                onClick={() => handleFetchExplanation(opt.id)}
                className={`w-full flex items-start gap-3 p-3.5 rounded-xl border text-left transition-all ${
                  isSelected ? 'border-teal-500 bg-teal-50/50 shadow-sm ring-1 ring-teal-500' : 'border-slate-200 hover:bg-slate-50'
                }`}
              >
                <div className={`p-2 rounded-lg ${opt.color} shrink-0`}>
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1">
                  <div className="font-semibold text-sm text-slate-900">{opt.label}</div>
                  <div className="text-xs text-slate-500 mt-0.5">{opt.desc}</div>
                </div>
              </button>
            );
          })}
        </div>

        {/* Result Panel */}
        {loading && (
          <div className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-center gap-2 text-sm text-slate-600">
            <RefreshCw className="w-4 h-4 animate-spin text-teal-600" />
            <span>{t('explain_preparing', currentLanguage)}</span>
          </div>
        )}

        {apiError && !loading && (
          <div className="mt-4 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{apiError}</span>
            </div>
            <button
              onClick={() => handleFetchExplanation(selectedMode)}
              className="px-3 py-1 rounded-lg bg-white border border-rose-300 text-rose-700 font-bold hover:bg-rose-100 transition-colors flex items-center gap-1 shrink-0"
            >
              <RotateCcw className="w-3 h-3" />
              <span>{t('explain_retry', currentLanguage)}</span>
            </button>
          </div>
        )}

        {result && !loading && (
          <div className="mt-5 p-4 rounded-xl bg-emerald-50/60 border border-emerald-200">
            <div className="flex items-center justify-between mb-2">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-800 uppercase tracking-wide">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                {t('explain_gentle_heading', currentLanguage)}
              </span>
              <div className="flex items-center gap-1.5">
                {isSpeaking ? (
                  <button
                    onClick={() => {
                      stopAllSpeech();
                      setIsSpeaking(false);
                    }}
                    className="text-xs flex items-center gap-1 font-semibold text-rose-700 hover:text-rose-900 bg-rose-50 px-2.5 py-1 rounded-md border border-rose-200 shadow-2xs hover:bg-rose-100 transition-colors"
                  >
                    <Square className="w-3 h-3 fill-rose-700" />
                    <span>{t('explain_stop_audio', currentLanguage)}</span>
                  </button>
                ) : (
                  <button
                    onClick={() => speakText(result.simplified_explanation, selectedMode === 'slower' ? 0.70 : 0.85)}
                    className="text-xs flex items-center gap-1 font-semibold text-teal-700 hover:text-teal-900 bg-white px-2.5 py-1 rounded-md border border-teal-200 shadow-2xs hover:bg-teal-50 transition-colors"
                  >
                    <Volume2 className="w-3.5 h-3.5" />
                    <span>{t('explain_read_aloud', currentLanguage)}</span>
                  </button>
                )}
              </div>
            </div>
            <p className="text-sm font-medium text-slate-800 leading-relaxed">
              {result.simplified_explanation}
            </p>

            {audioError && (
              <div className="mt-2.5 pt-2 border-t border-emerald-200/60 text-xs text-amber-800 flex items-center gap-1.5">
                <AlertCircle className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                <span>{audioError}</span>
                <button
                  onClick={() => speakText(result.simplified_explanation, selectedMode === 'slower' ? 0.70 : 0.85)}
                  className="ml-1 text-teal-800 underline font-semibold hover:text-teal-950"
                >
                  {t('explain_retry_audio', currentLanguage)}
                </button>
              </div>
            )}

            {result.source_proof && (
              <div className="mt-3 pt-3 border-t border-emerald-200/60 text-xs text-slate-600">
                <span className="font-semibold text-slate-700">{t('explain_source_quote', currentLanguage)}</span>
                <span className="italic ml-1">"{result.source_proof}"</span>
              </div>
            )}
          </div>
        )}

        <div className="mt-5 pt-3 border-t border-slate-100 flex justify-end">
          <button
            onClick={handleClose}
            className="px-5 py-2 rounded-xl text-sm font-semibold bg-slate-100 text-slate-700 hover:bg-slate-200 transition-colors"
          >
            {t('explain_close', currentLanguage)}
          </button>
        </div>
      </div>
    </div>
  );
};
