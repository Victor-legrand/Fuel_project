/**
 * Notifications locales pendant l'activité (MVP).
 *
 * Au démarrage d'une activité, on programme une notification par prise
 * planifiée. Les actions "Pris / +5 min / Ignorer" sont attachées via une
 * catégorie ; les réponses sont traitées dans le listener global (_layout).
 */

import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';
import type { FuelingEvent } from '../types';

export const FUELING_CATEGORY = 'fueling-reminder';
export const ACTION_TAKEN = 'taken';
export const ACTION_DELAY = 'delay';
export const ACTION_SKIP = 'skip';

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
  }),
});

export async function setupNotifications(): Promise<boolean> {
  const { status } = await Notifications.requestPermissionsAsync();
  if (status !== 'granted') return false;

  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync('fueling', {
      name: 'Rappels nutrition',
      importance: Notifications.AndroidImportance.MAX,
      vibrationPattern: [0, 400, 200, 400],
    });
  }

  await Notifications.setNotificationCategoryAsync(FUELING_CATEGORY, [
    { identifier: ACTION_TAKEN, buttonTitle: '✅ Pris' },
    { identifier: ACTION_DELAY, buttonTitle: '⏱ +5 min' },
    { identifier: ACTION_SKIP, buttonTitle: 'Ignorer' },
  ]);
  return true;
}

/** Programme les rappels d'un plan à partir de l'instant de départ. */
export async function scheduleFuelingNotifications(
  activityId: number,
  events: FuelingEvent[],
): Promise<void> {
  await cancelFuelingNotifications();
  const now = Date.now();
  for (const event of events) {
    if (event.status === 'taken' || event.status === 'skipped') continue;
    const fireDate = new Date(now + event.minute * 60 * 1000);
    await Notifications.scheduleNotificationAsync({
      content: {
        title: `⚡ Prends ${event.carbs_g} g de glucides`,
        body: event.instruction,
        categoryIdentifier: FUELING_CATEGORY,
        sound: true,
        data: { activityId, eventId: event.id, minute: event.minute },
      },
      trigger: { type: Notifications.SchedulableTriggerInputTypes.DATE, date: fireDate },
    });
  }
}

export async function cancelFuelingNotifications(): Promise<void> {
  await Notifications.cancelAllScheduledNotificationsAsync();
}

/** Reprogramme un rappel unique dans N minutes (action "Reporter"). */
export async function scheduleDelayedReminder(
  activityId: number,
  event: FuelingEvent,
  delayMinutes = 5,
): Promise<void> {
  await Notifications.scheduleNotificationAsync({
    content: {
      title: `⚡ Rappel : ${event.carbs_g} g de glucides`,
      body: event.instruction,
      categoryIdentifier: FUELING_CATEGORY,
      sound: true,
      data: { activityId, eventId: event.id, minute: event.minute + delayMinutes },
    },
    trigger: {
      type: Notifications.SchedulableTriggerInputTypes.TIME_INTERVAL,
      seconds: delayMinutes * 60,
    },
  });
}
