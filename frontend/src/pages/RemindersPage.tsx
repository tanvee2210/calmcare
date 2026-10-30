import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../utils/api';
import { Reminder } from '../types';
import { t } from '../utils/i18n';
import { NotificationBanner } from '../components/NotificationBanner';
import {
  Bell,
  CheckCircle2,
  Clock,
  AlertCircle,
  Activity,
  Heart,
  TrendingUp,
  AlertTriangle,
  Plus
} from 'lucide-react';

export const RemindersPage: React.FC = () => {
  const { user, activePlan, activeLanguage } = useAuth();
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  // Check-in state
  const [feeling, setFeeling] = useState<'better' | 'same' | 'worse'>('same');
  const [symptoms, setSymptoms] = useState<string[]>([]);
  const [completedMeds, setCompletedMeds] = useState(true);
  const [notes, setNotes] = useState('');
  const [checkinHistory, setCheckinHistory] = useState<any[]>([]);
  const [urgentAlert, setUrgentAlert] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const potentialSymptoms = [
    "Mild fatigue",
    "Slight surgical wound tenderness",
    "Severe chest pain or heaviness (Urgent)",
    "Shortness of breath at rest (Urgent)",
    "Dizziness or blackouts (Urgent)",
    "Fever above 101 F (Urgent)",
    "Nausea after food",
  ];

  useEffect(() => {
    loadReminders();
    loadHistory();
  }, []);

  const loadReminders = async () => {
    try {
      const data = await api.get<Reminder[]>('/api/reminders/list');
      setReminders(data);
    } catch (e) {
      console.warn("Could not load reminders:", e);
    }
  };

  const loadHistory = async () => {
    try {
      const data = await api.get<any>('/api/reminders/check-in/history');
      setCheckinHistory(data.checkins || []);
    } catch (e) {
      console.warn("Could not load history:", e);
    }
  };

  const handleReminderAction = async (reminderId: string, action: string) => {
    try {
      const res = await api.post<any>('/api/reminders/log-action', {
        reminder_id: reminderId,
        action,
      });
      setActionNotice(res.message);
      setTimeout(() => setActionNotice(null), 5000);
    } catch (e: any) {
      alert("Error logging action: " + e.message);
    }
  };

  const toggleSymptom = (sym: string) => {
    setSymptoms(prev =>
      prev.includes(sym) ? prev.filter(s => s !== sym) : [...prev, sym]
    );
  };

  const submitCheckin = async (e: React.FormEvent) => {
    e.preventDefault();
    setUrgentAlert(null);
    setSubmitting(true);

    try {
      const res = await api.post<any>('/api/reminders/check-in', {
        feeling_level: feeling,
        symptoms,
        completed_all_meds: completedMeds,
        notes: notes.trim() || undefined,
      });

      if (res.urgent_symptom_detected) {
        setUrgentAlert(res.urgent_guidance);
      } else {
        setActionNotice(t('rem_checkin_success', activeLanguage));
        setTimeout(() => setActionNotice(null), 4000);
      }

      setSymptoms([]);
      setNotes('');
      loadHistory();
    } catch (e: any) {
      alert("Error submitting check-in: " + (e.message || "Failed to save recovery check-in."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      
      {/* Real Browser Push Notifications Control */}
      <NotificationBanner />

      <div className="mb-6">
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
          <Bell className="w-7 h-7 text-teal-600" />
          {t('rem_title', activeLanguage)}
        </h1>
        <p className="text-sm text-slate-600 mt-1">
          {t('rem_subtitle', activeLanguage)}
        </p>
      </div>

      {actionNotice && (
        <div className="mb-6 p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{actionNotice}</span>
        </div>
      )}

      {urgentAlert && (
        <div className="mb-6 p-5 bg-rose-50 border-2 border-rose-300 rounded-2xl text-xs text-rose-900 space-y-2">
          <div className="flex items-center gap-2 font-bold text-rose-700 text-sm">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 animate-bounce" />
            <span>{t('rem_urgent_title', activeLanguage)}</span>
          </div>
          <p className="leading-relaxed">{urgentAlert}</p>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Column 1: Active In-App Reminder Times */}
        <div>
          <h2 className="text-base font-bold text-slate-900 mb-4 flex items-center gap-2">
            <Clock className="w-4 h-4 text-teal-600" />
            {t('rem_active_times', activeLanguage)}
          </h2>

          {reminders.length > 0 ? (
            <div className="space-y-3">
              {reminders.map(rem => (
                <div key={rem.id} className="p-4 bg-white rounded-2xl border border-slate-200 shadow-xs flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-900">{rem.medicine_name}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-teal-50 text-teal-700">
                        {rem.slot}
                      </span>
                    </div>
                    <span className="text-xs text-slate-500 block mt-0.5">
                      Dose: {rem.dose} • Time: <strong className="text-slate-800">{rem.preferred_time}</strong>
                    </span>
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => handleReminderAction(rem.id, 'taken')}
                      className="px-2.5 py-1 bg-teal-50 hover:bg-teal-100 text-teal-700 rounded-lg text-xs font-bold"
                    >
                      Taken
                    </button>
                    <button
                      onClick={() => handleReminderAction(rem.id, 'skipped')}
                      className="px-2.5 py-1 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-lg text-xs"
                    >
                      Skip
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-8 bg-white rounded-2xl border border-slate-200 text-center text-xs text-slate-500">
              <Clock className="w-8 h-8 text-slate-400 mx-auto mb-2" />
              {t('rem_no_active', activeLanguage)}
            </div>
          )}
        </div>

        {/* Column 2: Daily Recovery Check-in */}
        <div>
          <h2 className="text-base font-bold text-slate-900 mb-4 flex items-center gap-2">
            <Heart className="w-4 h-4 text-teal-600" />
            {t('rem_checkin_title', activeLanguage)}
          </h2>

          <form onSubmit={submitCheckin} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                {t('rem_how_feeling', activeLanguage)}
              </label>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { id: 'better', label: t('rem_feeling_better', activeLanguage) },
                  { id: 'same', label: t('rem_feeling_same', activeLanguage) },
                  { id: 'worse', label: t('rem_feeling_worse', activeLanguage) },
                ].map(opt => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setFeeling(opt.id as any)}
                    className={`py-2 px-2.5 rounded-xl border text-xs font-bold transition-all text-center ${
                      feeling === opt.id
                        ? 'bg-teal-600 text-white border-teal-600 shadow-xs'
                        : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                {t('rem_any_symptoms', activeLanguage)}
              </label>
              <div className="space-y-1.5">
                {potentialSymptoms.map(sym => {
                  const isChecked = symptoms.includes(sym);
                  const isUrgent = sym.includes('(Urgent)');
                  return (
                    <div
                      key={sym}
                      onClick={() => toggleSymptom(sym)}
                      className={`p-2 rounded-lg border text-xs cursor-pointer flex items-center justify-between transition-colors ${
                        isChecked
                          ? isUrgent
                            ? 'bg-rose-100 border-rose-300 text-rose-900 font-bold'
                            : 'bg-teal-50 border-teal-300 text-teal-900 font-bold'
                          : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      <span>{sym}</span>
                      {isChecked && <span className="font-bold">✓</span>}
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="flex items-center gap-2 pt-2">
              <input
                type="checkbox"
                id="meds-taken"
                checked={completedMeds}
                onChange={e => setCompletedMeds(e.target.checked)}
                className="rounded text-teal-600 focus:ring-teal-500 w-4 h-4 cursor-pointer"
              />
              <label htmlFor="meds-taken" className="text-xs font-medium text-slate-700 cursor-pointer">
                {t('rem_took_all_meds', activeLanguage)}
              </label>
            </div>

            <div>
              <input
                type="text"
                value={notes}
                onChange={e => setNotes(e.target.value)}
                placeholder={t('rem_notes_placeholder', activeLanguage)}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-xs outline-none focus:ring-2 focus:ring-teal-500 bg-slate-50 focus:bg-white"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white rounded-xl text-xs font-bold shadow-xs transition-all active:scale-95"
            >
              {submitting ? t('rem_submitting', activeLanguage) : t('rem_submit_checkin', activeLanguage)}
            </button>
          </form>
        </div>

      </div>

      {/* Recovery History Log */}
      {checkinHistory.length > 0 && (
        <div className="mt-8 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-teal-600" />
            {t('rem_recent_history', activeLanguage)}
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500 uppercase font-semibold">
                <tr>
                  <th className="pb-2">Date</th>
                  <th className="pb-2">Feeling</th>
                  <th className="pb-2">Reported Symptoms</th>
                  <th className="pb-2">Medicines Adherence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {checkinHistory.map((ch, idx) => (
                  <tr key={idx}>
                    <td className="py-2.5 text-slate-500">{ch.created_at.slice(0, 10)}</td>
                    <td className="py-2.5 capitalize font-bold text-slate-800">{ch.feeling_level}</td>
                    <td className="py-2.5 text-slate-600">
                      {ch.symptoms.length > 0 ? ch.symptoms.join(', ') : 'None reported'}
                    </td>
                    <td className="py-2.5">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        ch.completed_meds ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
                      }`}>
                        {ch.completed_meds ? 'Confirmed Taken' : 'Incomplete'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-[10px] text-slate-400 mt-3 italic">
            {t('rem_history_note', activeLanguage)}
          </p>
        </div>
      )}

    </div>
  );
};
