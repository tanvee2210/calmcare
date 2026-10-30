import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../utils/api';
import { CarePlan } from '../types';
import { EmergencyBanner } from '../components/EmergencyBanner';
import {
  ShieldCheck, Calendar, Volume2, Printer, Bell, MessageSquare,
  Layers, Upload, AlertTriangle, ArrowRight, Sparkles, FileText,
  Clock, Heart, ChevronRight, Activity, Stethoscope, RefreshCw
} from 'lucide-react';
import { t } from '../utils/i18n';

interface DashboardPageProps {
  onNavigate: (tab: string) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onNavigate }) => {
  const { user, activePlan, setActivePlan, activeLanguage } = useAuth();
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadRecentDocuments();
  }, [activeLanguage]);

  const loadRecentDocuments = async () => {
    setLoading(true);
    try {
      const docs = await api.get<any[]>('/api/documents/list');
      setDocuments(docs);
      if (docs.length > 0) {
        // Load latest document care plan in current active language
        if (!activePlan || activePlan.document_id !== docs[0].id || activePlan.language !== activeLanguage) {
          const latestDoc = await api.get<any>(`/api/documents/${docs[0].id}?lang=${encodeURIComponent(activeLanguage)}`);
          if (latestDoc.active_care_plan) {
            setActivePlan(latestDoc.active_care_plan);
          }
        }
      } else {
        // If current user has 0 documents, clear active plan so stale data doesn't persist
        setActivePlan(null);
      }
    } catch (e) {
      console.warn("Could not fetch documents:", e);
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status?: string) => {
    switch (status) {
      case 'verified_against_source':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-300">
            <ShieldCheck className="w-3.5 h-3.5" />
            {t('dash_status_verified', activeLanguage)}
          </span>
        );
      case 'fail_critical_conflict':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-800 border border-rose-300">
            <AlertTriangle className="w-3.5 h-3.5" />
            {t('dash_status_conflict', activeLanguage)}
          </span>
        );
      case 'review_required':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800 border border-amber-300">
            <Clock className="w-3.5 h-3.5" />
            {t('dash_status_review', activeLanguage)}
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-100 text-slate-700">
            {t('dash_status_ready', activeLanguage)}
          </span>
        );
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      
      {/* Emergency Guidance Banner */}
      <EmergencyBanner />

      {/* Welcome Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {t('dash_welcome', activeLanguage)}, {user?.name || 'Patient'}
            </h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-bold bg-teal-100 text-teal-800 border border-teal-200 capitalize">
              {user?.role || 'Patient'}
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            {t('dash_tagline', activeLanguage)}
          </p>
        </div>

        <button
          onClick={() => onNavigate('upload')}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-bold shadow-sm transition-all shrink-0"
        >
          <Upload className="w-4 h-4" />
          {t('nav_upload', activeLanguage)}
        </button>
      </div>

      {/* Hero Card: Primary Navigation to Understand Your Discharge Summary */}
      {activePlan ? (
        <div className="mb-8 rounded-2xl bg-gradient-to-br from-teal-700 via-teal-800 to-slate-900 text-white p-6 sm:p-8 shadow-xl relative overflow-hidden">
          <div className="absolute right-0 top-0 translate-x-10 -translate-y-10 w-72 h-72 bg-teal-500/10 rounded-full blur-3xl pointer-events-none"></div>

          <div className="relative z-10">
            <div className="flex items-center gap-2 mb-3">
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-400 text-teal-950">
                <ShieldCheck className="w-3.5 h-3.5" />
                {t('dash_ready_badge', activeLanguage)}
              </span>
              <span className="text-xs text-teal-200">
                {t('grade_level_label', activeLanguage)}: {activePlan.readability_level_label}
              </span>
            </div>

            <h2 className="text-2xl sm:text-3xl font-black tracking-tight text-white max-w-2xl">
              {t('guide_title', activeLanguage)}
            </h2>
            <p className="text-sm text-teal-100 mt-2 max-w-2xl leading-relaxed">
              {activePlan.patient_summary || `Your clear plain-language recovery guide explaining why you visited the hospital, your diagnosis, medicines, restrictions, and next steps.`}
            </p>

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <button
                onClick={() => onNavigate('recovery-guide')}
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white text-teal-950 font-extrabold text-sm hover:bg-teal-50 shadow-md transition-all active:scale-95"
              >
                <Heart className="w-4 h-4 text-teal-700 fill-teal-600/30" />
                {t('dash_read_guide_btn', activeLanguage)}
                <ChevronRight className="w-4 h-4" />
              </button>

              <button
                onClick={() => onNavigate('ask')}
                className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-teal-800/80 hover:bg-teal-800 text-white font-bold text-sm border border-teal-600 transition-all"
              >
                <MessageSquare className="w-4 h-4 text-teal-300" />
                {t('chat_title', activeLanguage)}
              </button>
            </div>

            {/* Quick stats snapshot */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 pt-6 border-t border-teal-700/60">
              <div className="p-2.5 rounded-xl bg-teal-900/60 border border-teal-700/50">
                <span className="text-xs text-teal-300 block">{t('dash_stat_diagnosis', activeLanguage)}</span>
                <span className="text-sm font-bold text-white truncate block mt-0.5">
                  {activePlan.plain_diagnosis.slice(0, 32)}...
                </span>
              </div>
              <div className="p-2.5 rounded-xl bg-teal-900/60 border border-teal-700/50">
                <span className="text-xs text-teal-300 block">{t('dash_stat_medicines', activeLanguage)}</span>
                <span className="text-sm font-bold text-white block mt-0.5">
                  {activePlan.medicines.length} {t('dash_stat_prescribed', activeLanguage)}
                </span>
              </div>
              <div className="p-2.5 rounded-xl bg-teal-900/60 border border-teal-700/50">
                <span className="text-xs text-teal-300 block">{t('dash_stat_appointment', activeLanguage)}</span>
                <span className="text-sm font-bold text-white block mt-0.5">
                  {activePlan.follow_ups[0]?.date || t('dash_stat_none_scheduled', activeLanguage)}
                </span>
              </div>
              <div className="p-2.5 rounded-xl bg-teal-900/60 border border-teal-700/50">
                <span className="text-xs text-teal-300 block">{t('dash_stat_verification', activeLanguage)}</span>
                <span className="text-sm font-bold text-emerald-300 block mt-0.5">
                  {activePlan.verification_status === 'verified_against_source' ? t('dash_stat_verified', activeLanguage) : t('dash_stat_review', activeLanguage)}
                </span>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="mb-8 rounded-2xl bg-white border border-slate-200 p-6 sm:p-8 shadow-sm">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-100 text-slate-700 mb-3">
              <Clock className="w-3.5 h-3.5 text-slate-500" />
              {t('dash_awaiting_title', activeLanguage)}
            </span>
            <h2 className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight">
              {t('dash_careplan_overview', activeLanguage)}
            </h2>
            <p className="text-xs sm:text-sm text-slate-600 mt-2 leading-relaxed">
              {t('dash_no_guide_desc', activeLanguage)}
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <button
                onClick={() => onNavigate('upload')}
                className="inline-flex items-center gap-2 px-5 py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-bold shadow-sm transition-all"
              >
                <Upload className="w-4 h-4" />
                {t('dash_upload_btn', activeLanguage)}
              </button>
            </div>
          </div>

          {/* Clean empty states snapshot */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 pt-6 border-t border-slate-100">
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <span className="text-xs text-slate-400 block font-medium">{t('dash_careplan_overview', activeLanguage)}</span>
              <span className="text-xs font-semibold text-slate-600 block mt-1">{t('dash_empty_guide', activeLanguage)}</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <span className="text-xs text-slate-400 block font-medium">{t('dash_stat_medicines', activeLanguage)}</span>
              <span className="text-xs font-semibold text-slate-600 block mt-1">{t('dash_empty_meds', activeLanguage)}</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <span className="text-xs text-slate-400 block font-medium">{t('dash_stat_appointment', activeLanguage)}</span>
              <span className="text-xs font-semibold text-slate-600 block mt-1">{t('dash_empty_appt', activeLanguage)}</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <span className="text-xs text-slate-400 block font-medium">{t('dash_stat_verification', activeLanguage)}</span>
              <span className="text-xs font-semibold text-slate-600 block mt-1">{t('dash_empty_verif', activeLanguage)}</span>
            </div>
          </div>
        </div>
      )}

      {/* Patient Recovery Tools Grid */}
      <div className="mb-8">
        <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 mb-4 flex items-center justify-between">
          <span>{t('dash_actions_heading', activeLanguage)}</span>
          {activePlan && (
            <span className="text-xs text-teal-700 font-semibold normal-case">
              {t('dash_active_plan_lbl', activeLanguage)}: {activePlan.condition_category.toUpperCase()}
            </span>
          )}
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          
          {/* 1. Recovery Guide */}
          <div
            onClick={() => onNavigate('recovery-guide')}
            className="p-5 bg-white hover:bg-teal-50/40 rounded-2xl border border-slate-200 hover:border-teal-300 shadow-2xs transition-all cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-teal-100 text-teal-700 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
              <Heart className="w-5 h-5" />
            </div>
            <h4 className="text-base font-bold text-slate-900 group-hover:text-teal-900">
              {t('nav_recovery_guide', activeLanguage)}
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              {t('dash_card_guide_desc', activeLanguage)}
            </p>
          </div>

          {/* 2. 7-Day Timetable */}
          <div
            onClick={() => onNavigate('timetable')}
            className="p-5 bg-white hover:bg-teal-50/40 rounded-2xl border border-slate-200 hover:border-teal-300 shadow-2xs transition-all cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-sky-100 text-sky-700 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
              <Calendar className="w-5 h-5" />
            </div>
            <h4 className="text-base font-bold text-slate-900 group-hover:text-teal-900">
              {t('nav_timetable', activeLanguage)}
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              {t('dash_card_tt_desc', activeLanguage)}
            </p>
          </div>

          {/* 3. Ask My Discharge Summary */}
          <div
            onClick={() => onNavigate('ask')}
            className="p-5 bg-white hover:bg-teal-50/40 rounded-2xl border border-slate-200 hover:border-teal-300 shadow-2xs transition-all cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-emerald-100 text-emerald-700 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
              <MessageSquare className="w-5 h-5" />
            </div>
            <h4 className="text-base font-bold text-slate-900 group-hover:text-teal-900">
              {t('nav_ask_summary', activeLanguage)}
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              {t('dash_card_ask_desc', activeLanguage)}
            </p>
          </div>

          {/* 4. Structured Care Plan */}
          <div
            onClick={() => onNavigate('careplan')}
            className="p-5 bg-white hover:bg-teal-50/40 rounded-2xl border border-slate-200 hover:border-teal-300 shadow-2xs transition-all cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-purple-100 text-purple-700 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h4 className="text-base font-bold text-slate-900 group-hover:text-teal-900">
              {t('nav_care_plan', activeLanguage)}
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              {t('dash_card_plan_desc', activeLanguage)}
            </p>
          </div>

          {/* 5. Printable Fridge Sheet */}
          <div
            onClick={() => onNavigate('fridgesheet')}
            className="p-5 bg-white hover:bg-teal-50/40 rounded-2xl border border-slate-200 hover:border-teal-300 shadow-2xs transition-all cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-amber-100 text-amber-700 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
              <Printer className="w-5 h-5" />
            </div>
            <h4 className="text-base font-bold text-slate-900 group-hover:text-teal-900">
              {t('dash_card_fridge_title', activeLanguage)}
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              {t('dash_card_fridge_desc', activeLanguage)}
            </p>
          </div>

          {/* 6. Teach-Back Understanding Check */}
          <div
            onClick={() => onNavigate('teachback')}
            className="p-5 bg-white hover:bg-teal-50/40 rounded-2xl border border-slate-200 hover:border-teal-300 shadow-2xs transition-all cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-rose-100 text-rose-700 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
              <Layers className="w-5 h-5" />
            </div>
            <h4 className="text-base font-bold text-slate-900 group-hover:text-teal-900">
              {t('nav_teach_back', activeLanguage)}
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              {t('dash_card_tb_desc', activeLanguage)}
            </p>
          </div>

        </div>
      </div>

      {/* Developer & Evaluation Link Card */}
      <div className="p-4 rounded-xl bg-slate-100 border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-600">
        <div className="flex items-center gap-2">
          <Stethoscope className="w-4 h-4 text-teal-700 shrink-0" />
          <span>
            {t('dash_reviewer_banner', activeLanguage)}
          </span>
        </div>
        <button
          onClick={() => onNavigate('clinical')}
          className="font-bold text-teal-700 hover:text-teal-900 hover:underline shrink-0"
        >
          {t('dash_open_eval_btn', activeLanguage)}
        </button>
      </div>

    </div>
  );
};
