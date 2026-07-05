/**
 * Écran "activité en cours" — le cœur de l'expérience pendant l'effort.
 * Tout est gros, contrasté, actionnable d'un pouce fatigué.
 */

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import {
  addManualIntake,
  confirmEvent,
  delayEvent,
  getActivity,
  getPlan,
  skipEvent,
} from '@/api/endpoints';
import { Button, Card, Stat } from '@/components/ui';
import { cancelFuelingNotifications, scheduleDelayedReminder } from '@/services/notifications';
import { colors, font, radius, spacing } from '@/theme';
import type { Activity, FuelingPlan } from '@/types';

function formatElapsed(totalSeconds: number): string {
  const h = Math.floor(totalSeconds / 3600);
  const m = Math.floor((totalSeconds % 3600) / 60);
  const s = totalSeconds % 60;
  return `${h > 0 ? `${h}:` : ''}${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

export default function Live() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const activityId = Number(id);
  const [activity, setActivity] = useState<Activity | null>(null);
  const [plan, setPlan] = useState<FuelingPlan | null>(null);
  const [now, setNow] = useState(Date.now());

  const reload = useCallback(() => {
    getActivity(activityId).then(setActivity).catch(() => {});
    getPlan(activityId).then(setPlan).catch(() => {});
  }, [activityId]);

  useEffect(() => {
    reload();
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [reload]);

  const elapsedSeconds = useMemo(() => {
    if (!activity?.started_at) return 0;
    return Math.max(0, Math.floor((now - new Date(activity.started_at).getTime()) / 1000));
  }, [activity, now]);
  const elapsedMinute = Math.floor(elapsedSeconds / 60);

  const events = plan?.events ?? [];
  const takenCarbs = events
    .filter((e) => e.status === 'taken')
    .reduce((sum, e) => sum + e.carbs_g, 0);
  const nextEvent = events.find((e) => e.status === 'planned' || e.status === 'delayed');
  const lateMinutes = nextEvent ? Math.max(0, elapsedMinute - nextEvent.minute) : 0;

  const onTaken = async () => {
    if (!nextEvent) return;
    try {
      await confirmEvent(activityId, nextEvent.id, elapsedMinute);
      reload();
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Action impossible');
    }
  };

  const onDelay = async () => {
    if (!nextEvent) return;
    try {
      await delayEvent(activityId, nextEvent.id, 5);
      await scheduleDelayedReminder(activityId, nextEvent, 5);
      reload();
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Action impossible');
    }
  };

  const onSkip = async () => {
    if (!nextEvent) return;
    try {
      await skipEvent(activityId, nextEvent.id);
      reload();
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Action impossible');
    }
  };

  const onManualIntake = () => {
    // Prise rapide hors plan : choix simple de 3 quantités.
    Alert.alert('Prise manuelle', 'Combien de glucides ?', [
      { text: '15 g', onPress: () => addManualIntake(activityId, elapsedMinute, 15).then(reload) },
      { text: '25 g', onPress: () => addManualIntake(activityId, elapsedMinute, 25).then(reload) },
      { text: '40 g', onPress: () => addManualIntake(activityId, elapsedMinute, 40).then(reload) },
      { text: 'Annuler', style: 'cancel' },
    ]);
  };

  const finish = async () => {
    await cancelFuelingNotifications();
    router.replace(`/activity/${activityId}/feedback`);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Text style={styles.timer}>{formatElapsed(elapsedSeconds)}</Text>

      <Card>
        <View style={styles.statsRow}>
          <Stat label="pris" value={`${takenCarbs} g`} accent />
          <Stat label="prévu" value={`${plan?.summary.total_carbs ?? 0} g`} />
          <Stat label="cible" value={`${plan?.carbs_per_hour ?? 0} g/h`} />
        </View>
      </Card>

      {nextEvent ? (
        <Card style={[styles.nextCard, lateMinutes > 2 && { borderColor: colors.danger }]}>
          <Text style={styles.nextLabel}>
            {lateMinutes > 2 ? `⚠️ En retard de ${lateMinutes} min` : 'Prochaine prise'}
          </Text>
          <Text style={styles.nextMinute}>à {nextEvent.minute} min</Text>
          <Text style={styles.nextInstruction}>{nextEvent.instruction}</Text>
          <Text style={styles.nextCarbs}>{nextEvent.carbs_g} g de glucides</Text>

          <Button title="✅ J'ai pris" onPress={onTaken} />
          <View style={styles.secondaryActions}>
            <View style={{ flex: 1 }}>
              <Button title="+5 min" variant="secondary" onPress={onDelay} />
            </View>
            <View style={{ flex: 1 }}>
              <Button title="Ignorer" variant="ghost" onPress={onSkip} />
            </View>
          </View>
        </Card>
      ) : (
        <Card>
          <Text style={styles.nextLabel}>Toutes les prises sont faites 💪</Text>
        </Card>
      )}

      <Button title="＋ Ajouter une prise manuelle" variant="secondary" onPress={onManualIntake} />
      <Button title="🏁 Terminer l'activité" variant="danger" onPress={finish} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  timer: {
    color: colors.text, fontSize: 64, fontWeight: '900', textAlign: 'center',
    fontVariant: ['tabular-nums'], marginVertical: spacing.md,
  },
  statsRow: { flexDirection: 'row' },
  nextCard: { borderColor: colors.primary, borderRadius: radius.xl },
  nextLabel: { color: colors.textSecondary, fontSize: font.small, fontWeight: '700', textTransform: 'uppercase', letterSpacing: 1 },
  nextMinute: { color: colors.primary, fontSize: font.title, fontWeight: '800', marginTop: spacing.xs },
  nextInstruction: { color: colors.text, fontSize: font.subtitle, marginTop: spacing.sm, lineHeight: 28 },
  nextCarbs: { color: colors.accent, fontSize: font.subtitle, fontWeight: '800', marginVertical: spacing.sm },
  secondaryActions: { flexDirection: 'row', gap: spacing.sm },
});
