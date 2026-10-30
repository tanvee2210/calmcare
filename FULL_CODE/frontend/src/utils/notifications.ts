// CalmCare Real Browser Notification Engine
// Integrates HTML5 Notification API + Service Worker + Duplicate-Protected Medicine Scheduler

export type NotificationPermissionState = 'granted' | 'denied' | 'default' | 'unsupported';

export function isNotificationSupported(): boolean {
  return typeof window !== 'undefined' && 'Notification' in window;
}

export function getNotificationPermission(): NotificationPermissionState {
  if (!isNotificationSupported()) return 'unsupported';
  return Notification.permission as NotificationPermissionState;
}

export async function requestNotificationPermission(): Promise<NotificationPermissionState> {
  if (!isNotificationSupported()) {
    return 'unsupported';
  }

  try {
    const permission = await Notification.requestPermission();
    if (permission === 'granted') {
      // Register service worker if supported
      if ('serviceWorker' in navigator) {
        try {
          await navigator.serviceWorker.register('/sw.js');
        } catch (swErr) {
          console.warn('Service Worker registration skipped or failed:', swErr);
        }
      }
    }
    return permission as NotificationPermissionState;
  } catch (err) {
    console.warn('Failed to request notification permission:', err);
    return Notification.permission as NotificationPermissionState;
  }
}

export async function showBrowserNotification(
  title: string,
  body: string,
  tag?: string
): Promise<boolean> {
  if (!isNotificationSupported()) return false;
  if (Notification.permission !== 'granted') return false;

  const notifOptions: NotificationOptions = {
    body,
    icon: '/vite.svg',
    tag: tag || `calmcare-${Date.now()}`,
  };

  // Try via ServiceWorkerRegistration if active
  if ('serviceWorker' in navigator) {
    try {
      const reg = await navigator.serviceWorker.ready;
      if (reg && reg.showNotification) {
        await reg.showNotification(title, notifOptions);
        return true;
      }
    } catch {
      // fallback to window.Notification
    }
  }

  try {
    new Notification(title, notifOptions);
    return true;
  } catch (e) {
    console.warn('Could not display direct notification:', e);
    return false;
  }
}

export async function sendTestNotification(): Promise<boolean> {
  const perm = await requestNotificationPermission();
  if (perm !== 'granted') {
    return false;
  }
  return showBrowserNotification(
    'CalmCare Medicine Reminders Active',
    'Notifications are enabled! You will receive verified alerts for your scheduled recovery medicines.'
  );
}

// Background Medicine Reminder Scheduler
let reminderIntervalId: any = null;

export function startMedicineReminderScheduler(getReminders: () => Promise<any[]>) {
  if (reminderIntervalId) {
    clearInterval(reminderIntervalId);
  }

  const checkScheduledReminders = async () => {
    if (getNotificationPermission() !== 'granted') return;

    try {
      const reminders = await getReminders();
      if (!reminders || !reminders.length) return;

      const now = new Date();
      // Format current time as HH:MM AM/PM
      let hours = now.getHours();
      const minutes = now.getMinutes();
      const ampm = hours >= 12 ? 'PM' : 'AM';
      hours = hours % 12;
      hours = hours ? hours : 12; // 0 should be 12
      const formattedHours = hours < 10 ? `0${hours}` : `${hours}`;
      const formattedMinutes = minutes < 10 ? `0${minutes}` : `${minutes}`;
      const currentTimeStr = `${formattedHours}:${formattedMinutes} ${ampm}`;

      const todayDate = now.toISOString().split('T')[0];
      const dispatchedKey = `calmcare_notifs_${todayDate}`;
      const dispatchedRaw = localStorage.getItem(dispatchedKey);
      const dispatchedSet: Set<string> = new Set(dispatchedRaw ? JSON.parse(dispatchedRaw) : []);

      for (const rem of reminders) {
        // Preferred time format e.g. "08:30 AM" or "10:00 PM"
        const prefTime = (rem.preferred_time || '').trim().toUpperCase();
        if (!prefTime) continue;

        // Check hour & minute match
        const [timePart, meridiem] = prefTime.split(' ');
        if (!timePart || !meridiem) continue;
        const [targetH, targetM] = timePart.split(':');
        const targetHNum = parseInt(targetH, 10);
        const targetMNum = parseInt(targetM, 10);

        // Allow 2-minute window
        const curTotalMin = (ampm === 'PM' && hours !== 12 ? hours + 12 : ampm === 'AM' && hours === 12 ? 0 : hours) * 60 + minutes;
        const targetTotalMin = (meridiem === 'PM' && targetHNum !== 12 ? targetHNum + 12 : meridiem === 'AM' && targetHNum === 12 ? 0 : targetHNum) * 60 + targetMNum;

        if (Math.abs(curTotalMin - targetTotalMin) <= 2) {
          const notifId = `${rem.id || rem.medicine_name}_${rem.slot || 'slot'}`;
          if (!dispatchedSet.has(notifId)) {
            dispatchedSet.add(notifId);
            localStorage.setItem(dispatchedKey, JSON.stringify(Array.from(dispatchedSet)));

            const title = `CalmCare: Time for ${rem.medicine_name}`;
            const body = `Scheduled Dose: ${rem.dose || '1 dose'} (${rem.slot || 'Routine'})\nPlease take with water as documented in your care plan.`;
            showBrowserNotification(title, body, `calmcare-rem-${notifId}-${todayDate}`);
          }
        }
      }
    } catch (err) {
      console.warn('Error in reminder scheduler:', err);
    }
  };

  // Run initial check and then every 30 seconds
  checkScheduledReminders();
  reminderIntervalId = setInterval(checkScheduledReminders, 30000);
}

export function stopMedicineReminderScheduler() {
  if (reminderIntervalId) {
    clearInterval(reminderIntervalId);
    reminderIntervalId = null;
  }
}
