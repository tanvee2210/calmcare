import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../utils/api';
import { CaregiverShare } from '../types';
import { t } from '../utils/i18n';
import {
  Users, UserPlus, ShieldAlert, CheckCircle2, XCircle, Lock,
  Calendar, Check, Clock, AlertCircle, RefreshCw, ChevronDown, ChevronUp
} from 'lucide-react';

interface AdherenceRecord {
  medicine_name: string;
  slot: string;
  dose: string;
  status: 'Taken' | 'Pending' | 'Missed';
  taken_at?: string;
  log_date: string;
}

interface AdherenceSummary {
  patient_id: string;
  patient_name: string;
  date: string;
  total_medicines: number;
  taken_count: number;
  adherence_percentage: number;
  records: AdherenceRecord[];
}

export const CaregiverAccessPage: React.FC<{ onNavigate?: (tab: string) => void }> = ({ onNavigate }) => {
  const { user, setActivePlan, activeLanguage } = useAuth();
  const [caregivers, setCaregivers] = useState<CaregiverShare[]>([]);
  const [sharedPatients, setSharedPatients] = useState<any[]>([]);
  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [permissionType, setPermissionType] = useState<string>('view_and_remind');
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  // Caregiver adherence state per patient
  const [patientAdherence, setPatientAdherence] = useState<Record<string, AdherenceSummary>>({});
  const [patientDate, setPatientDate] = useState<Record<string, string>>({});
  const [loadingAdherence, setLoadingAdherence] = useState<Record<string, boolean>>({});
  const [expandedAdherence, setExpandedAdherence] = useState<Record<string, boolean>>({});

  useEffect(() => {
    loadCaregivers();
    loadSharedPatients();
  }, []);

  const loadCaregivers = async () => {
    try {
      const data = await api.get<CaregiverShare[]>('/api/caregivers/list');
      setCaregivers(data);
    } catch (e) {
      console.warn("Could not load caregivers:", e);
    }
  };

  const loadSharedPatients = async () => {
    try {
      const data = await api.get<any[]>('/api/caregivers/shared-with-me');
      setSharedPatients(data);
      // Auto-load adherence for all shared patients
      const todayStr = new Date().toISOString().split('T')[0];
      for (const p of data) {
        loadPatientAdherence(p.patient_id, todayStr);
      }
    } catch (e) {
      console.warn("Could not load shared patients:", e);
    }
  };

  const loadPatientAdherence = async (patientId: string, date?: string) => {
    const queryDate = date || patientDate[patientId] || new Date().toISOString().split('T')[0];
    setLoadingAdherence(prev => ({ ...prev, [patientId]: true }));
    try {
      const data = await api.get<AdherenceSummary>(`/api/caregivers/adherence/${patientId}?date=${queryDate}`);
      setPatientAdherence(prev => ({ ...prev, [patientId]: data }));
      setPatientDate(prev => ({ ...prev, [patientId]: queryDate }));
    } catch (e) {
      console.warn(`Could not load adherence for patient ${patientId}:`, e);
    } finally {
      setLoadingAdherence(prev => ({ ...prev, [patientId]: false }));
    }
  };

  // Auto-refresh adherence every 30 seconds
  useEffect(() => {
    if (sharedPatients.length === 0) return;
    const interval = setInterval(() => {
      for (const p of sharedPatients) {
        loadPatientAdherence(p.patient_id);
      }
    }, 30000);
    return () => clearInterval(interval);
  }, [sharedPatients, patientDate]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setNotice(null);

    const perms = permissionType === 'view_and_remind'
      ? ['view_plan', 'manage_reminders']
      : ['view_plan', 'read_only'];

    try {
      await api.post('/api/caregivers/invite', {
        caregiver_email: email,
        caregiver_name: name,
        permissions: perms,
      });
      setNotice(`Granted authorized access to ${name} (${email}).`);
      setEmail('');
      setName('');
      loadCaregivers();
    } catch (err: any) {
      alert("Error inviting caregiver: " + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleViewPatientPlan = async (patientId: string) => {
    try {
      const res = await api.get<any>(`/api/caregivers/patient-plan/${patientId}`);
      if (res && res.care_plan) {
        sessionStorage.setItem('calmcare_caregiver_mode', JSON.stringify({
          patient_id: patientId,
          patient_name: res.patient_name || 'Patient',
          patient_email: res.patient_email || '',
          permissions: res.permissions || []
        }));
        setActivePlan(res.care_plan);
        if (onNavigate) {
          onNavigate('recovery-guide');
        }
      } else {
        alert("This patient has not uploaded a discharge summary yet.");
      }
    } catch (err: any) {
      alert("Notice: " + (err.message || "Unable to access patient plan. Consent may be revoked or pending."));
    }
  };

  const handleRevoke = async (shareId: string) => {
    try {
      await api.put(`/api/caregivers/${shareId}/status`, {
        status: 'revoked',
      });
      setNotice("Caregiver access has been successfully revoked.");
      loadCaregivers();
    } catch (err: any) {
      alert("Error revoking access: " + err.message);
    }
  };

  const toggleExpand = (patientId: string) => {
    setExpandedAdherence(prev => ({
      ...prev,
      [patientId]: prev[patientId] === undefined ? false : !prev[patientId]
    }));
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      
      <div className="mb-6">
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
          <Users className="w-7 h-7 text-teal-600" />
          {t('cg_title', activeLanguage)}
        </h1>
        <p className="text-sm text-slate-600 mt-1">
          {t('cg_subtitle', activeLanguage)}
        </p>
      </div>

      {notice && (
        <div className="mb-6 p-4 bg-teal-50 border border-teal-200 rounded-xl text-xs text-teal-900 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-teal-600 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Patients Who Granted Access to You & Live Adherence Monitoring */}
      {sharedPatients.length > 0 && (
        <div className="bg-white p-6 rounded-2xl border border-teal-200 shadow-xs mb-8">
          <div className="flex items-center gap-2 mb-1">
            <h3 className="text-base font-bold text-slate-900">
              {t('cg_shared_title', activeLanguage)}
            </h3>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-teal-100 text-teal-800">
              {sharedPatients.length} Authorized
            </span>
          </div>
          <p className="text-xs text-slate-500 mb-6">
            {t('cg_shared_desc', activeLanguage)}
          </p>

          <div className="space-y-6">
            {sharedPatients.map(sp => {
              const adh = patientAdherence[sp.patient_id];
              const currentDate = patientDate[sp.patient_id] || new Date().toISOString().split('T')[0];
              const isExpanded = expandedAdherence[sp.patient_id] !== false; // default open
              const isRefreshing = loadingAdherence[sp.patient_id];

              return (
                <div
                  key={sp.share_id}
                  className="rounded-2xl border border-teal-100 bg-teal-50/30 overflow-hidden shadow-xs"
                >
                  {/* Patient Header Card */}
                  <div className="p-4 bg-white border-b border-teal-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-slate-900">{sp.patient_name}</span>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">
                          ACTIVE ACCESS
                        </span>
                      </div>
                      <span className="text-xs text-slate-500 block mt-0.5">{sp.patient_email}</span>
                      <span className="text-[10px] text-teal-700 font-medium">
                        Permissions: {sp.permissions.join(', ')}
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleViewPatientPlan(sp.patient_id)}
                        className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs font-bold shadow-xs active:scale-95 transition-all"
                      >
                        {t('cg_view_guide', activeLanguage)}
                      </button>
                      <button
                        onClick={() => toggleExpand(sp.patient_id)}
                        className="p-2 text-slate-500 hover:text-slate-800 rounded-lg hover:bg-slate-100 transition-colors"
                        title="Toggle adherence view"
                      >
                        {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>

                  {/* Live Adherence Monitoring Section */}
                  {isExpanded && (
                    <div className="p-5 space-y-4">
                      
                      {/* Controls Bar: Date Selector & Refresh */}
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-teal-100/60">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-slate-800">
                            {t('cg_adherence_monitor', activeLanguage)}
                          </span>
                        </div>

                        <div className="flex items-center gap-3">
                          <div className="flex items-center gap-1.5 bg-white px-2.5 py-1 rounded-xl border border-slate-200 text-xs">
                            <Calendar className="w-3.5 h-3.5 text-teal-600" />
                            <span className="text-slate-500">{t('cg_select_date', activeLanguage)}</span>
                            <input
                              type="date"
                              value={currentDate}
                              onChange={(e) => loadPatientAdherence(sp.patient_id, e.target.value)}
                              className="font-bold text-slate-800 bg-transparent outline-none cursor-pointer"
                            />
                          </div>

                          <button
                            onClick={() => loadPatientAdherence(sp.patient_id, currentDate)}
                            disabled={isRefreshing}
                            className="p-1.5 bg-white hover:bg-teal-50 border border-slate-200 text-teal-700 rounded-lg text-xs flex items-center gap-1"
                            title={t('cg_refresh_btn', activeLanguage)}
                          >
                            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin' : ''}`} />
                          </button>
                        </div>
                      </div>

                      {/* Adherence Summary Bar */}
                      {adh ? (
                        <>
                          <div className="bg-white p-3.5 rounded-xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                            <div>
                              <span className="text-xs font-bold text-slate-700 block">
                                {t('cg_adherence_summary', activeLanguage)}{' '}
                                <strong className="text-teal-700">
                                  {adh.taken_count} of {adh.total_medicines} medicines confirmed taken
                                </strong>
                              </span>
                              <span className="text-[11px] text-slate-500">
                                Log date: {adh.date}
                              </span>
                            </div>

                            <div className="flex items-center gap-2 min-w-[140px]">
                              <div className="flex-1 bg-slate-100 rounded-full h-2.5 overflow-hidden border border-slate-200">
                                <div
                                  className="bg-emerald-500 h-full rounded-full transition-all duration-500"
                                  style={{ width: `${adh.adherence_percentage}%` }}
                                />
                              </div>
                              <span className="text-xs font-extrabold text-emerald-700">
                                {adh.adherence_percentage}%
                              </span>
                            </div>
                          </div>

                          {/* Medicine Table */}
                          {adh.records && adh.records.length > 0 ? (
                            <div className="overflow-x-auto bg-white rounded-xl border border-slate-200">
                              <table className="w-full text-left text-xs">
                                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                                  <tr>
                                    <th className="py-2.5 px-3">Medicine & Dose</th>
                                    <th className="py-2.5 px-3">Scheduled Slot</th>
                                    <th className="py-2.5 px-3">Status</th>
                                    <th className="py-2.5 px-3">Confirmed At</th>
                                  </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100">
                                  {adh.records.map((rec, rIdx) => {
                                    let badgeColor = 'bg-slate-100 text-slate-700 border-slate-200';
                                    let statusLabel = t('cg_status_pending', activeLanguage);

                                    if (rec.status === 'Taken') {
                                      badgeColor = 'bg-emerald-100 text-emerald-800 border-emerald-300';
                                      statusLabel = t('cg_status_taken', activeLanguage);
                                    } else if (rec.status === 'Missed') {
                                      badgeColor = 'bg-rose-100 text-rose-800 border-rose-300';
                                      statusLabel = t('cg_status_missed', activeLanguage);
                                    }

                                    return (
                                      <tr key={rIdx} className="hover:bg-slate-50/50">
                                        <td className="py-2.5 px-3">
                                          <span className="font-bold text-slate-900 block">{rec.medicine_name}</span>
                                          <span className="text-[11px] text-slate-500">{rec.dose}</span>
                                        </td>
                                        <td className="py-2.5 px-3">
                                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-teal-50 text-teal-800 border border-teal-200">
                                            {rec.slot}
                                          </span>
                                        </td>
                                        <td className="py-2.5 px-3">
                                          <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${badgeColor}`}>
                                            {rec.status === 'Taken' ? (
                                              <Check className="w-3 h-3" />
                                            ) : rec.status === 'Missed' ? (
                                              <XCircle className="w-3 h-3" />
                                            ) : (
                                              <Clock className="w-3 h-3" />
                                            )}
                                            {statusLabel}
                                          </span>
                                        </td>
                                        <td className="py-2.5 px-3 text-slate-500 font-mono text-[11px]">
                                          {rec.taken_at ? (
                                            new Date(rec.taken_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                                          ) : (
                                            '—'
                                          )}
                                        </td>
                                      </tr>
                                    );
                                  })}
                                </tbody>
                              </table>
                            </div>
                          ) : (
                            <p className="text-xs text-slate-400 italic text-center py-4 bg-white rounded-xl border border-slate-200">
                              No scheduled medicines recorded for this date.
                            </p>
                          )}
                        </>
                      ) : (
                        <div className="p-4 bg-white rounded-xl border border-slate-200 text-center text-xs text-slate-500">
                          {isRefreshing ? t('loading', activeLanguage) : 'No adherence data available.'}
                        </div>
                      )}

                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Authorize a Caregiver Form */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs mb-8">
        <h2 className="text-base font-bold text-slate-900 mb-2 flex items-center gap-2">
          <UserPlus className="w-4 h-4 text-teal-600" />
          {t('cg_invite_title', activeLanguage)}
        </h2>
        <p className="text-xs text-slate-500 mb-4">
          {t('cg_invite_desc', activeLanguage)}
        </p>

        <form onSubmit={handleInvite} className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <input
            type="text"
            required
            value={name}
            onChange={e => setName(e.target.value)}
            placeholder={t('cg_member_name', activeLanguage)}
            className="px-3 py-2.5 rounded-xl border border-slate-200 text-xs focus:ring-2 focus:ring-teal-500 outline-none"
          />
          <input
            type="email"
            required
            value={email}
            onChange={e => setEmail(e.target.value)}
            placeholder={t('cg_member_email', activeLanguage)}
            className="px-3 py-2.5 rounded-xl border border-slate-200 text-xs focus:ring-2 focus:ring-teal-500 outline-none"
          />
          <select
            value={permissionType}
            onChange={e => setPermissionType(e.target.value)}
            className="px-3 py-2.5 rounded-xl border border-slate-200 text-xs focus:ring-2 focus:ring-teal-500 outline-none bg-white text-slate-700"
          >
            <option value="view_and_remind">{t('cg_perm_full', activeLanguage)}</option>
            <option value="view_only">{t('cg_perm_readonly', activeLanguage)}</option>
          </select>
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white rounded-xl text-xs font-bold shadow-xs active:scale-95 transition-all"
          >
            {loading ? t('loading', activeLanguage) : t('cg_grant_btn', activeLanguage)}
          </button>
        </form>
      </div>

      {/* Currently Authorized Caregivers List */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-4">
          {t('cg_active_caregivers', activeLanguage)}
        </h3>

        {caregivers.length > 0 ? (
          <div className="space-y-3">
            {caregivers.map(c => (
              <div key={c.id} className="p-4 rounded-xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-slate-900">{c.caregiver_name}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      c.status === 'active' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'
                    }`}>
                      {c.status.toUpperCase()}
                    </span>
                  </div>
                  <span className="text-xs text-slate-500 block mt-0.5">{c.caregiver_email}</span>
                  <span className="text-[10px] text-teal-700 font-medium">
                    Permissions: {c.permissions.join(', ')}
                  </span>
                </div>

                {c.status === 'active' && (
                  <button
                    onClick={() => handleRevoke(c.id)}
                    className="px-3 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 rounded-lg text-xs font-bold border border-rose-200 active:scale-95"
                  >
                    {t('cg_revoke', activeLanguage)}
                  </button>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400 italic text-center py-6">
            {t('cg_no_caregivers', activeLanguage)}
          </p>
        )}
      </div>

    </div>
  );
};
