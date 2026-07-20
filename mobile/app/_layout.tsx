import React, { useEffect } from 'react';
import { Stack, router } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import * as Notifications from 'expo-notifications';
import { useAuth } from '@/store/auth';
import { confirmEvent, delayEvent, skipEvent } from '@/api/endpoints';
import {
  ACTION_DELAY,
  ACTION_SKIP,
  ACTION_TAKEN,
  setupNotifications,
} from '@/services/notifications';
import { colors } from '@/theme';

export default function RootLayout() {
  const bootstrap = useAuth((s) => s.bootstrap);

  useEffect(() => {
    bootstrap();
    setupNotifications();

    // Actions directement depuis la notification : Pris / +5 min / Ignorer.
    const sub = Notifications.addNotificationResponseReceivedListener(async (response) => {
      const { activityId, eventId } = response.notification.request.content.data as {
        activityId?: number;
        eventId?: number;
      };
      if (!activityId || !eventId) return;
      try {
        if (response.actionIdentifier === ACTION_TAKEN) {
          await confirmEvent(activityId, eventId);
        } else if (response.actionIdentifier === ACTION_DELAY) {
          await delayEvent(activityId, eventId, 5);
        } else if (response.actionIdentifier === ACTION_SKIP) {
          await skipEvent(activityId, eventId);
        } else {
          // Tap sur la notification : ouvrir l'écran activité en cours.
          router.push(`/activity/${activityId}/live`);
        }
      } catch {
        // hors ligne : l'écran live permettra de resynchroniser
      }
    });
    return () => sub.remove();
  }, [bootstrap]);

  return (
    <>
      <StatusBar style="light" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: colors.background },
          headerTintColor: colors.text,
          headerTitleStyle: { fontWeight: '700' },
          contentStyle: { backgroundColor: colors.background },
        }}
      >
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen name="(auth)/login" options={{ title: 'Connexion' }} />
        <Stack.Screen name="(auth)/register" options={{ title: 'Créer un compte' }} />
        <Stack.Screen name="onboarding" options={{ title: 'Bienvenue', headerBackVisible: false }} />
        <Stack.Screen name="profile-setup" options={{ title: 'Mon profil athlète' }} />
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="activity/new" options={{ title: 'Nouvelle activité' }} />
        <Stack.Screen name="activity/[id]/recommendation" options={{ title: 'Recommandation' }} />
        <Stack.Screen name="activity/[id]/plan" options={{ title: 'Plan nutritionnel' }} />
        <Stack.Screen name="activity/[id]/live" options={{ title: 'Activité en cours', headerBackVisible: false }} />
        <Stack.Screen name="activity/[id]/feedback" options={{ title: 'Feedback' }} />
        <Stack.Screen name="activity/[id]/summary" options={{ title: 'Bilan nutrition' }} />
        <Stack.Screen name="digestive-profile" options={{ title: 'Profil digestif' }} />
        <Stack.Screen name="product/new" options={{ title: 'Nouveau produit' }} />
      </Stack>
    </>
  );
}
