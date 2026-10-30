import React, { useState, useEffect } from 'react';
import { Bell, BellRing, AlertCircle, CheckCircle2, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { t } from '../utils/i18n';
import {
  getNotificationPermission,
  requestNotificationPermission,
  sendTestNotification,
  NotificationPermissionState
} from '../utils/notifications';

export const NotificationBanner: React.FC = () => {
  const { activeLanguage } = useAuth();
  const [permission, setPermission] = useState<NotificationPermissionState>('default');
  const [testSent, setTestSent] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setPermission(getNotificationPermission());
  }, []);

  const handleEnable = async () => {
    setLoading(true);
    const result = await requestNotificationPermission();
    setPermission(result);
    setLoading(false);
    if (result === 'granted') {
      sendTestNotification();
    }
  };

  const handleTest = async () => {
    setTestSent(true);
    await sendTestNotification();
    setTimeout(() => setTestSent(false), 4000);
  };

  if (permission === 'unsupported') {
    return null;
  }

  return (
    <div className="mb-6 p-4 rounded-2xl border bg-white shadow-xs transition-all border-slate-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className={`p-2.5 rounded-xl shrink-0 ${
            permission === 'granted'
              ? 'bg-emerald-50 text-emerald-600 border border-emerald-200'
              : permission === 'denied'
              ? 'bg-rose-50 text-rose-600 border border-rose-200'
              : 'bg-teal-50 text-teal-600 border border-teal-200'
          }`}>
            {permission === 'granted' ? (
              <BellRing className="w-5 h-5 animate-pulse" />
            ) : permission === 'denied' ? (
              <AlertCircle className="w-5 h-5" />
            ) : (
              <Bell className="w-5 h-5" />
            )}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                {t('notif_banner_title', activeLanguage)}
              </h3>
              {permission === 'granted' && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                  <ShieldCheck className="w-3 h-3" />
                  {t('notif_enabled_badge', activeLanguage)}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              {permission === 'denied'
                ? t('notif_blocked_desc', activeLanguage)
                : t('notif_banner_desc', activeLanguage)}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {permission === 'granted' ? (
            <button
              onClick={handleTest}
              disabled={testSent}
              className="px-3.5 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 active:scale-95"
            >
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              {testSent ? 'Alert Dispatched!' : t('notif_test_btn', activeLanguage)}
            </button>
          ) : permission === 'denied' ? (
            <div className="text-right">
              <span className="text-[11px] font-bold text-rose-600 block">
                {t('notif_blocked_title', activeLanguage)}
              </span>
            </div>
          ) : (
            <button
              onClick={handleEnable}
              disabled={loading}
              className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs font-bold shadow-xs active:scale-95 transition-all flex items-center gap-1.5"
            >
              <Bell className="w-3.5 h-3.5" />
              {loading ? t('loading', activeLanguage) : t('notif_enable_btn', activeLanguage)}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
