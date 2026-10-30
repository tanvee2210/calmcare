import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { t, localizeMedicalText } from '../utils/i18n';
import { api } from '../utils/api';
import { CarePlan } from '../types';
import { Printer, Download, Heart, AlertTriangle } from 'lucide-react';

export const FridgeSheetPage: React.FC = () => {
  const { activePlan, activeLanguage } = useAuth();
  const [displayPlan, setDisplayPlan] = useState<CarePlan | null>(activePlan || null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    const loadPlan = async () => {
      let currentPlan = activePlan;
      if (!currentPlan) {
        try {
          const docs = await api.get<any[]>('/api/documents/list');
          if (docs && docs.length > 0) {
            const docDetails = await api.get<any>(`/api/documents/${docs[0].id}`);
            currentPlan = docDetails.active_care_plan || docDetails.care_plan;
          }
        } catch (e) {
          console.warn("Could not load initial care plan:", e);
        }
      }

      if (!currentPlan) {
        if (isMounted) setDisplayPlan(null);
        return;
      }

      // If active language is non-English, proactively request latest verified translation
      if (activeLanguage !== 'en') {
        try {
          const res = await api.post<any>('/api/careplan/translate', {
            care_plan_id: currentPlan.id,
            target_language: activeLanguage
          });
          if (isMounted && res?.care_plan) {
            setDisplayPlan(res.care_plan);
            return;
          }
        } catch (err) {
          console.warn("Could not fetch translated fridge plan from API:", err);
        }
      }

      if (isMounted) {
        setDisplayPlan(currentPlan);
      }
    };

    loadPlan();

    return () => {
      isMounted = false;
    };
  }, [activePlan?.id, activeLanguage]);

  if (!displayPlan) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <h2 className="text-xl font-bold text-slate-900">{t('fridge_no_plan', activeLanguage)}</h2>
        <p className="text-sm text-slate-500 mt-2">{t('fridge_no_plan_desc', activeLanguage)}</p>
      </div>
    );
  }

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPdf = async () => {
    setDownloading(true);
    setDownloadError(null);
    try {
      const fallback = `CalmCare_Fridge_Sheet_${displayPlan.id.slice(0, 8)}_${activeLanguage}.pdf`;
      await api.download(`/api/printable/fridge-sheet/${displayPlan.id}?lang=${encodeURIComponent(activeLanguage)}`, fallback);
    } catch (e: any) {
      console.warn("Direct PDF download fallback to print:", e);
      setDownloadError(e.message || "Failed to download PDF. Opening print dialog instead.");
      setTimeout(() => {
        window.print();
      }, 500);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      
      {/* Top Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 no-print">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
            <Printer className="w-6 h-6 text-teal-600" />
            {t('fridge_title', activeLanguage)}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {t('fridge_subtitle', activeLanguage)}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handlePrint}
            className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-xl text-xs font-bold shadow-sm flex items-center gap-1.5 transition-colors"
          >
            <Printer className="w-4 h-4" /> {t('fridge_print_btn', activeLanguage)}
          </button>
          <button
            onClick={handleDownloadPdf}
            disabled={downloading}
            className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs font-bold shadow-sm flex items-center gap-1.5 transition-colors disabled:opacity-50"
          >
            <Download className="w-4 h-4" /> {downloading ? t('fridge_downloading', activeLanguage) : t('fridge_download_btn', activeLanguage)}
          </button>
        </div>
      </div>

      {/* The Printable 1-Page Fridge Sheet Container */}
      <div className="bg-white border-2 border-slate-300 rounded-2xl p-8 shadow-md print:shadow-none print:border-none print:p-0 print:m-0 text-slate-900">
        
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b-2 border-teal-600 mb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center font-bold">
              <Heart className="w-6 h-6 fill-white" />
            </div>
            <div>
              <h2 className="text-xl font-black text-slate-900 tracking-tight">
                {t('fridge_recovery_plan', activeLanguage)}
              </h2>
              <span className="text-[11px] text-teal-800 font-bold tracking-wider uppercase block">
                {t('fridge_action_sheet', activeLanguage)}
              </span>
            </div>
          </div>

          <div className="text-right">
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-300">
              ✓ {t('verified_stamp', activeLanguage)}
            </span>
            <span className="text-[10px] text-slate-400 block mt-1">{t('fridge_lbl_date', activeLanguage)}: {displayPlan.created_at.slice(0, 10)}</span>
          </div>
        </div>

        {/* Patient / Diagnosis Summary */}
        <div className="p-3 bg-teal-50/70 rounded-xl border border-teal-200 mb-5">
          <span className="text-[10px] font-bold uppercase tracking-wider text-teal-800 block">
            {t('sec_findings', activeLanguage)}
          </span>
          <p className="text-sm font-bold text-teal-950 mt-0.5">
            {localizeMedicalText(displayPlan.plain_diagnosis, activeLanguage)}
          </p>
        </div>

        {/* 1. Medicines Table */}
        <div className="mb-5">
          <h3 className="text-xs font-black uppercase tracking-wider text-slate-900 mb-2 border-b border-slate-200 pb-1">
            1. {t('sec_medicines', activeLanguage)}
          </h3>
          <table className="w-full text-left text-xs border border-slate-200">
            <thead className="bg-slate-100 border-b border-slate-200 text-slate-700">
              <tr>
                <th className="p-2 font-bold">{t('fridge_th_med', activeLanguage)}</th>
                <th className="p-2 font-bold">{t('fridge_th_dose', activeLanguage)}</th>
                <th className="p-2 font-bold">{t('fridge_th_freq', activeLanguage)}</th>
                <th className="p-2 font-bold">{t('fridge_th_timing', activeLanguage)}</th>
                <th className="p-2 font-bold">{t('fridge_th_duration', activeLanguage)}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {displayPlan.medicines.map((m, i) => (
                <tr key={i}>
                  <td className="p-2 font-bold text-slate-900">
                    {m.name}
                    {m.generic_name && (
                      <span className="block text-[10px] text-slate-500 font-normal">{m.generic_name}</span>
                    )}
                  </td>
                  <td className="p-2 font-mono font-bold text-teal-800">
                    {m.prescribed_dose || (m.dose && m.dose !== 'Not specified' ? `${m.dose} ${m.unit}` : t('lbl_not_specified', activeLanguage))}
                  </td>
                  <td className="p-2 font-medium">{localizeMedicalText(m.frequency, activeLanguage)}</td>
                  <td className="p-2 text-slate-700">{localizeMedicalText(m.timing, activeLanguage) || t('lbl_as_directed', activeLanguage)}</td>
                  <td className="p-2 font-medium">{localizeMedicalText(m.duration, activeLanguage) || t('lbl_not_specified', activeLanguage)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* 2. Warning Signs - Immediate Emergency */}
        <div className="mb-5 p-4 rounded-xl border-2 border-rose-300 bg-rose-50/40">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-black uppercase tracking-wider text-rose-900 flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-rose-600" />
              2. {t('sec_warnings', activeLanguage)}
            </h3>
            <span className="text-[11px] font-bold text-rose-700 bg-white px-2 py-0.5 rounded border border-rose-200">
              {t('emergency_call_btn', activeLanguage)}
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs text-rose-950 font-medium">
            {displayPlan.warning_signs.map((w, idx) => (
              <div key={idx} className="flex items-start gap-1.5">
                <span className="text-rose-600 font-bold">•</span>
                <span>{localizeMedicalText(w.sign, activeLanguage)} ({localizeMedicalText(w.plain_meaning, activeLanguage)})</span>
              </div>
            ))}
          </div>
        </div>

        {/* 3. Follow-up Appointment & Restrictions */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs pt-2 border-t border-slate-200">
          <div>
            <h4 className="font-bold uppercase tracking-wider text-slate-700 mb-1">
              3. {t('sec_appointment', activeLanguage)}
            </h4>
            {displayPlan.follow_ups.length > 0 ? (
              <p className="font-medium text-slate-900">
                {t('fridge_lbl_date', activeLanguage)} <span className="font-bold text-teal-700">{displayPlan.follow_ups[0].date || t('lbl_confirm_clinic', activeLanguage)}</span><br />
                {t('fridge_lbl_dept', activeLanguage)} {displayPlan.follow_ups[0].department || t('lbl_opd', activeLanguage)}<br />
                {t('fridge_lbl_doctor', activeLanguage)} {displayPlan.follow_ups[0].doctor || t('lbl_consultant', activeLanguage)}
              </p>
            ) : (
              <p className="text-slate-500">{t('fridge_confirm_hospital', activeLanguage)}</p>
            )}
          </div>

          <div>
            <h4 className="font-bold uppercase tracking-wider text-slate-700 mb-1">
              4. {t('sec_home_care', activeLanguage)}
            </h4>
            {displayPlan.instructions.slice(0, 3).map((inst, i) => (
              <p key={i} className="text-slate-800">
                • {localizeMedicalText(inst.plain_language_explanation || inst.source_instruction, activeLanguage)}
              </p>
            ))}
          </div>
        </div>

        {/* Footer Notice */}
        <div className="mt-6 pt-3 border-t border-slate-200 text-[10px] text-slate-400 text-center">
          {t('fridge_footer_note', activeLanguage)}
        </div>
      </div>

    </div>
  );
};
