import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../utils/api';
import { SevenDayTimetable } from '../types';
import { t } from '../utils/i18n';
import { NotificationBanner } from '../components/NotificationBanner';
import {
  Calendar, Clock, Sun, Sunrise, Sunset, Moon, Bell, CheckCircle2,
  CalendarDays, CheckSquare, Square
} from 'lucide-react';

export const MedicineTimetablePage: React.FC = () => {
  const { activePlan, activeLanguage } = useAuth();
  const [timetable, setTimetable] = useState<SevenDayTimetable | null>(null);
  const [loading, setLoading] = useState(false);
  const [reminderSaved, setReminderSaved] = useState<string | null>(null);
  const [selectedDate, setSelectedDate] = useState<string>(() => {
    return new Date().toISOString().split('T')[0];
  });
  const [adherenceMap, setAdherenceMap] = useState<Record<string, boolean>>({});
  const [savingKey, setSavingKey] = useState<string | null>(null);

  useEffect(() => {
    if (activePlan) {
      loadTimetable();
    }
  }, [activePlan, activeLanguage]);

  useEffect(() => {
    if (activePlan) {
      loadAdherence(selectedDate);
    }
  }, [activePlan, selectedDate]);

  const loadTimetable = async () => {
    if (!activePlan) return;
    setLoading(true);
    try {
      const data = await api.get<SevenDayTimetable>(`/api/reminders/timetable/${activePlan.id}?lang=${encodeURIComponent(activeLanguage)}`);
      setTimetable(data);
    } catch (e) {
      console.warn("Failed to load timetable:", e);
    } finally {
      setLoading(false);
    }
  };

  const loadAdherence = async (date: string) => {
    try {
      const res = await api.get<{ date: string; records: any[] }>(`/api/reminders/adherence?date=${date}`);
      const map: Record<string, boolean> = {};
      if (res && res.records) {
        for (const r of res.records) {
          const key = `${r.medicine_name.trim().toLowerCase()}_${r.slot.trim().toLowerCase()}`;
          map[key] = Boolean(r.taken);
        }
      }
      setAdherenceMap(map);
    } catch (e) {
      console.warn("Could not load adherence:", e);
    }
  };

  const toggleMedicineTaken = async (medName: string, slot: string, dose?: string) => {
    const key = `${medName.trim().toLowerCase()}_${slot.trim().toLowerCase()}`;
    const nextTaken = !adherenceMap[key];

    // Optimistic update
    setAdherenceMap(prev => ({ ...prev, [key]: nextTaken }));
    setSavingKey(key);

    try {
      await api.post('/api/reminders/adherence', {
        care_plan_id: activePlan?.id || 'active_plan',
        medicine_name: medName,
        slot,
        dose: dose || '',
        log_date: selectedDate,
        taken: nextTaken,
      });
    } catch (e: any) {
      // Revert on error
      setAdherenceMap(prev => ({ ...prev, [key]: !nextTaken }));
      alert("Error saving medicine adherence: " + e.message);
    } finally {
      setSavingKey(null);
    }
  };

  const setReminderPreference = async (medName: string, dose: string, slot: string) => {
    try {
      await api.post('/api/reminders/create', {
        medicine_name: medName,
        dose,
        reminder_slot: slot,
        user_preferred_time: slot.includes('Morning') ? '08:30 AM' : slot.includes('Bedtime') ? '10:00 PM' : '01:30 PM',
      });
      setReminderSaved(`${t('tt_saved_reminder', activeLanguage)} ${medName}`);
      setTimeout(() => setReminderSaved(null), 3500);
    } catch (e: any) {
      alert("Error saving reminder preference: " + e.message);
    }
  };

  const getSlotIcon = (name: string) => {
    if (name.includes('Morning') || name.includes('सुबह')) return <Sunrise className="w-5 h-5 text-amber-500" />;
    if (name.includes('Afternoon') || name.includes('दोपहर')) return <Sun className="w-5 h-5 text-orange-500" />;
    if (name.includes('Evening') || name.includes('शाम')) return <Sunset className="w-5 h-5 text-rose-500" />;
    return <Moon className="w-5 h-5 text-indigo-500" />;
  };

  if (!activePlan) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <h2 className="text-xl font-bold text-slate-900">{t('tt_no_plan', activeLanguage)}</h2>
        <p className="text-xs text-slate-500 mt-2">{t('tt_no_plan_desc', activeLanguage)}</p>
      </div>
    );
  }

  const todayStr = new Date().toISOString().split('T')[0];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      
      {/* Real Browser Push Notifications Banner */}
      <NotificationBanner />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
            <Calendar className="w-7 h-7 text-teal-600" />
            {t('tt_title', activeLanguage)}
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            {t('tt_subtitle', activeLanguage)}
          </p>
        </div>

        {/* Date Selector for Adherence Checklist */}
        <div className="flex items-center gap-2 bg-white px-3 py-1.5 rounded-xl border border-slate-200 shadow-xs">
          <CalendarDays className="w-4 h-4 text-teal-600" />
          <span className="text-xs font-bold text-slate-700">{t('tt_date', activeLanguage)}:</span>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="text-xs font-semibold text-slate-800 bg-transparent outline-none cursor-pointer"
          />
          {selectedDate === todayStr && (
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-teal-100 text-teal-800">
              {t('tt_today', activeLanguage)}
            </span>
          )}
        </div>
      </div>

      {reminderSaved && (
        <div className="mb-6 p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>{reminderSaved}</span>
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-xs text-slate-500">
          {t('tt_loading', activeLanguage)}
        </div>
      ) : timetable ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {timetable.slots.map((slot, idx) => (
              <div key={idx} className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 pb-3 border-b border-slate-100 mb-3">
                    {getSlotIcon(slot.slot_name)}
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{slot.slot_name}</h3>
                      <p className="text-[11px] text-slate-500">{slot.time_guidance}</p>
                    </div>
                  </div>

                  {slot.medicines.length > 0 ? (
                    <div className="space-y-2.5">
                      {slot.medicines.map((m, mIdx) => {
                        const key = `${m.name.trim().toLowerCase()}_${slot.slot_name.trim().toLowerCase()}`;
                        const isTaken = Boolean(adherenceMap[key]);
                        const isSaving = savingKey === key;

                        return (
                          <div
                            key={mIdx}
                            className={`p-3 rounded-xl border transition-all flex items-center justify-between gap-3 ${
                              isTaken
                                ? 'bg-emerald-50/70 border-emerald-200'
                                : 'bg-slate-50 border-slate-200'
                            }`}
                          >
                            <div className="min-w-0 flex-1">
                              <span className={`text-xs font-bold block truncate ${
                                isTaken ? 'text-emerald-950 line-through opacity-80' : 'text-slate-900'
                              }`}>
                                {m.name}
                              </span>
                              <span className="text-[11px] text-teal-700 font-mono font-medium block">
                                {t('tt_take', activeLanguage)} {m.dose} {m.unit} • {m.timing || m.frequency}
                              </span>
                            </div>

                            <div className="flex items-center gap-2 shrink-0">
                              {/* In-App Reminder Bell Button */}
                              <button
                                onClick={() => setReminderPreference(m.name, m.dose, slot.slot_name)}
                                title={t('tt_add_reminder', activeLanguage)}
                                className="p-1.5 bg-white hover:bg-teal-50 border border-slate-200 text-teal-700 rounded-lg text-xs transition-colors"
                              >
                                <Bell className="w-3.5 h-3.5" />
                              </button>

                              {/* Daily Medicine-Taken Checkbox */}
                              <button
                                type="button"
                                disabled={isSaving}
                                onClick={() => toggleMedicineTaken(m.name, slot.slot_name, m.dose)}
                                className={`px-2.5 py-1.5 rounded-lg border text-xs font-semibold flex items-center gap-1.5 transition-all select-none active:scale-95 ${
                                  isTaken
                                    ? 'bg-emerald-600 text-white border-emerald-600 shadow-xs'
                                    : 'bg-white hover:bg-slate-100 text-slate-700 border-slate-300'
                                }`}
                                title={isTaken ? t('tt_taken', activeLanguage) : t('tt_mark_taken', activeLanguage)}
                              >
                                {isTaken ? (
                                  <CheckSquare className="w-3.5 h-3.5 text-white" />
                                ) : (
                                  <Square className="w-3.5 h-3.5 text-slate-400" />
                                )}
                                <span className="text-[11px]">
                                  {isTaken ? t('tt_taken', activeLanguage) : t('tt_mark_taken', activeLanguage)}
                                </span>
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400 italic py-4 text-center">
                      {t('tt_no_meds_slot', activeLanguage)}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Safety Rule Note on Timetables */}
          <div className="p-4 bg-teal-50/70 border border-teal-200 rounded-2xl text-xs text-teal-900 space-y-1">
            <span className="font-bold block text-teal-950">{t('tt_safety_boundary', activeLanguage)}</span>
            {timetable.notes.map((note, i) => (
              <p key={i}>• {note}</p>
            ))}
          </div>
        </div>
      ) : null}

    </div>
  );
};
