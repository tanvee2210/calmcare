import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../utils/api';
import { t } from '../utils/i18n';
import { GitCompare, AlertTriangle, CheckCircle2, ArrowRight, Info, RefreshCw, ShieldAlert } from 'lucide-react';

interface CarePlanOption {
  id: string;
  version: number;
  condition_category: string;
  created_at: string;
}

export const VersionComparePage: React.FC = () => {
  const { activePlan, activeLanguage } = useAuth();
  const [oldPlanId, setOldPlanId] = useState('');
  const [newPlanId, setNewPlanId] = useState('');
  const [diffResult, setDiffResult] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Available plans list
  const [availablePlans, setAvailablePlans] = useState<CarePlanOption[]>([]);

  useEffect(() => {
    loadUserPlans();
  }, [activePlan]);

  const loadUserPlans = async () => {
    try {
      const docs = await api.get<any[]>('/api/documents');
      if (docs && docs.length > 0) {
        // Collect care plans for each document
        const plans: CarePlanOption[] = [];
        for (const doc of docs) {
          try {
            const plan = await api.get<any>(`/api/careplan/by-document/${doc.id}`);
            if (plan && plan.id) {
              plans.push({
                id: plan.id,
                version: plan.version || 1,
                condition_category: plan.condition_category || doc.filename,
                created_at: plan.created_at || doc.created_at
              });
            }
          } catch (e) {
            // Ignore if plan not yet generated
          }
        }
        setAvailablePlans(plans);
        if (plans.length >= 2) {
          setOldPlanId(plans[1].id);
          setNewPlanId(plans[0].id);
        } else if (plans.length === 1 && activePlan) {
          setNewPlanId(activePlan.id);
        }
      }
    } catch (e) {
      console.warn("Could not load plans for compare selector:", e);
    }
  };

  const handleCompare = async () => {
    if (!oldPlanId.trim() || !newPlanId.trim()) return;
    setError(null);
    setLoading(true);
    try {
      const data = await api.get<any>(`/api/diff/compare?old_plan_id=${encodeURIComponent(oldPlanId.trim())}&new_plan_id=${encodeURIComponent(newPlanId.trim())}`);
      setDiffResult(data);
    } catch (e: any) {
      setError(e.message || "Failed to compare versions. Please ensure both Plan IDs exist.");
    } finally {
      setLoading(false);
    }
  };

  const setPresetDemo = () => {
    setOldPlanId("plan-case-cardiac-001");
    setNewPlanId("plan-case-edge-conflict-006");
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 font-sans">
      
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
          <GitCompare className="w-7 h-7 text-teal-600" />
          {t('diff_title', activeLanguage)}
        </h1>
        <p className="text-sm text-slate-600 mt-1">
          {t('diff_subtitle', activeLanguage)}
        </p>
      </div>

      {/* Helpful Patient Guidance Box */}
      <div className="mb-6 p-4 rounded-2xl bg-teal-50/70 border border-teal-200 text-xs text-teal-950 flex items-start gap-3 shadow-2xs">
        <Info className="w-5 h-5 text-teal-700 shrink-0 mt-0.5" />
        <div className="space-y-1">
          <span className="font-bold text-teal-900 block text-sm">
            {t('diff_why_title', activeLanguage)}
          </span>
          <p className="leading-relaxed">
            {t('diff_why_desc', activeLanguage)}
          </p>
        </div>
      </div>

      {/* Comparison Selector Card */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-bold text-slate-900">
            {t('diff_select_title', activeLanguage)}
          </h2>
          <button
            onClick={setPresetDemo}
            className="text-[11px] font-bold text-teal-700 hover:text-teal-900 underline"
          >
            {t('diff_sample_btn', activeLanguage)}
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
          <div>
            <label className="text-xs font-bold text-slate-700 block mb-1">
              {t('diff_old_label', activeLanguage)}
            </label>
            {availablePlans.length > 0 && (
              <select
                value={oldPlanId}
                onChange={e => setOldPlanId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs bg-white mb-2 font-medium"
              >
                <option value="">{t('diff_choose_saved', activeLanguage)}</option>
                {availablePlans.map(p => (
                  <option key={p.id} value={p.id}>
                    v{p.version}: {p.condition_category} ({new Date(p.created_at).toLocaleDateString()})
                  </option>
                ))}
              </select>
            )}
            <input
              type="text"
              value={oldPlanId}
              onChange={e => setOldPlanId(e.target.value)}
              placeholder={t('diff_old_placeholder', activeLanguage)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono"
            />
          </div>

          <div>
            <label className="text-xs font-bold text-slate-700 block mb-1">
              {t('diff_new_label', activeLanguage)}
            </label>
            {availablePlans.length > 0 && (
              <select
                value={newPlanId}
                onChange={e => setNewPlanId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs bg-white mb-2 font-medium"
              >
                <option value="">{t('diff_choose_saved', activeLanguage)}</option>
                {availablePlans.map(p => (
                  <option key={p.id} value={p.id}>
                    v{p.version}: {p.condition_category} ({new Date(p.created_at).toLocaleDateString()})
                  </option>
                ))}
              </select>
            )}
            <input
              type="text"
              value={newPlanId}
              onChange={e => setNewPlanId(e.target.value)}
              placeholder={t('diff_new_placeholder', activeLanguage)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono"
            />
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-800">
            {error}
          </div>
        )}

        <button
          onClick={handleCompare}
          disabled={loading || !oldPlanId.trim() || !newPlanId.trim()}
          className="px-5 py-2.5 bg-teal-600 text-white rounded-xl text-xs font-bold hover:bg-teal-700 disabled:opacity-50 flex items-center gap-2 shadow-sm transition-all active:scale-95"
        >
          {loading ? (
            <>
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>{t('diff_running_btn', activeLanguage)}</span>
            </>
          ) : (
            <>
              <GitCompare className="w-3.5 h-3.5" />
              <span>{t('diff_run_btn', activeLanguage)}</span>
            </>
          )}
        </button>
      </div>

      {/* Results View */}
      {diffResult && (
        <div className="space-y-6">
          {/* Medication Changes Card */}
          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center justify-between">
              <span>{t('diff_med_title', activeLanguage)}</span>
              <span className="text-xs text-slate-500 font-normal">
                {diffResult.medicine_changes.length} {t('diff_differences_identified', activeLanguage)}
              </span>
            </h3>

            {diffResult.medicine_changes.length > 0 ? (
              <div className="space-y-3">
                {diffResult.medicine_changes.map((ch: any, i: number) => {
                  const isNew = ch.change_type === 'newly_prescribed';
                  const isRemoved = ch.change_type === 'discontinued_or_removed';

                  return (
                    <div
                      key={i}
                      className={`p-4 rounded-xl border flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 ${
                        isNew
                          ? 'bg-emerald-50/70 border-emerald-200'
                          : isRemoved
                          ? 'bg-rose-50/70 border-rose-200'
                          : 'bg-blue-50/70 border-blue-200'
                      }`}
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-slate-900">{ch.medicine}</span>
                          <span
                            className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
                              isNew
                                ? 'bg-emerald-200/80 text-emerald-900'
                                : isRemoved
                                ? 'bg-rose-200/80 text-rose-900'
                                : 'bg-blue-200/80 text-blue-900'
                            }`}
                          >
                            {ch.change_type.replace(/_/g, ' ')}
                          </span>
                        </div>
                        <div className="text-xs text-slate-600 mt-1 flex items-center gap-2">
                          <span className="text-slate-500">Previous: <span className="line-through">{ch.old_value}</span></span>
                          <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
                          <span className="font-semibold text-slate-900">New: {ch.new_value}</span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>{t('diff_no_changes', activeLanguage)}</span>
              </div>
            )}
          </div>

          {/* Date Differences */}
          {diffResult.date_changes && diffResult.date_changes.length > 0 && (
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900 mb-3">
                {t('diff_date_title', activeLanguage)}
              </h3>
              <div className="space-y-2">
                {diffResult.date_changes.map((dc: any, idx: number) => (
                  <div key={idx} className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 text-xs">
                    <span className="font-bold text-slate-800 block mb-1">{dc.field}</span>
                    <span className="text-slate-600">Old Date: {dc.old_date} → New Date: <strong className="text-teal-700">{dc.new_date}</strong></span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Affected Active Reminders Card */}
          {diffResult.affected_active_reminders && diffResult.affected_active_reminders.length > 0 && (
            <div className="bg-amber-50 border border-amber-300 p-6 rounded-2xl shadow-sm">
              <h3 className="text-sm font-bold text-amber-950 mb-2 flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-amber-600" />
                {t('diff_reminders_title', activeLanguage)}
              </h3>
              <p className="text-xs text-amber-800 mb-3">
                {t('diff_reminders_desc', activeLanguage)}
              </p>
              <ul className="space-y-2 text-xs text-amber-950 font-medium">
                {diffResult.affected_active_reminders.map((ar: string, i: number) => (
                  <li key={i} className="flex items-start gap-2 bg-white/70 p-2.5 rounded-lg border border-amber-200">
                    <span className="font-bold text-amber-700">•</span>
                    <span>{ar}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Action Safeguard Warning */}
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600 flex items-start gap-2.5">
            <ShieldAlert className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
            <p>
              <strong>{t('diff_safeguard_title', activeLanguage)}</strong> {t('diff_safeguard_desc', activeLanguage)}
            </p>
          </div>
        </div>
      )}

    </div>
  );
};
