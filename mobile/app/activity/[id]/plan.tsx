import React, { useCallback, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useFocusEffect, useLocalSearchParams } from 'expo-router';
import { getPlan, startActivity } from '@/api/endpoints';
import { Button, Card, Stat } from '@/components/ui';
import { scheduleFuelingNotifications, setupNotifications } from '@/services/notifications';
import { colors, font, spacing } from '@/theme';
import type { FuelingPlan } from '@/types';

function formatMinute(minute: number): string {
  const h = Math.floor(minute / 60);
  const m = minute % 60;
  return h > 0 ? `${h}h${m.toString().padStart(2, '0')}` : `${m} min`;
}

export default function Plan() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const activityId = Number(id);
  const [plan, setPlan] = useState<FuelingPlan | null>(null);
  const [starting, setStarting] = useState(false);

  useFocusEffect(
    useCallback(() => {
      getPlan(activityId).then(setPlan).catch(() => {});
    }, [activityId]),
  );

  const start = async () => {
    if (!plan) return;
    setStarting(true);
    try {
      const granted = await setupNotifications();
      if (!granted) {
        Alert.alert(
          'Notifications désactivées',
          "Sans notifications, tu devras suivre le plan depuis l'écran. Tu peux les activer dans les réglages du téléphone.",
        );
      }
      await startActivity(activityId);
      // Programme un rappel local par prise planifiée.
      await scheduleFuelingNotifications(activityId, plan.events);
      router.replace(`/activity/${activityId}/live`);
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Démarrage impossible');
    } finally {
      setStarting(false);
    }
  };

  if (!plan) return <View style={styles.container} />;

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Card>
        <View style={styles.statsRow}>
          <Stat label="total" value={`${plan.summary.total_carbs} g`} accent />
          <Stat label="moyenne" value={`${plan.summary.avg_carbs_per_hour} g/h`} />
          <Stat label="gels" value={`${plan.summary.gel_count}`} />
        </View>
      </Card>

      <Card>
        <Text style={styles.sectionTitle}>🎒 À emporter</Text>
        {Object.entries(plan.summary.products_to_carry).map(([name, count]) => (
          <Text key={name} style={styles.carryItem}>
            {count} × {name}
          </Text>
        ))}
      </Card>

      <Text style={styles.sectionTitle}>Timeline</Text>
      {plan.events.map((event) => (
        <Card key={event.id} style={styles.eventCard}>
          <View style={styles.eventHeader}>
            <Text style={styles.eventMinute}>{formatMinute(event.minute)}</Text>
            <Text style={styles.eventCarbs}>{event.carbs_g} g</Text>
          </View>
          <Text style={styles.eventInstruction}>{event.instruction}</Text>
          <Text style={styles.eventReason}>{event.reason}</Text>
          {event.caffeine_mg > 0 && <Text style={styles.caffeine}>☕ {event.caffeine_mg} mg de caféine</Text>}
        </Card>
      ))}

      <Button title="🚀 Démarrer l'activité" onPress={start} loading={starting} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  statsRow: { flexDirection: 'row' },
  sectionTitle: { color: colors.text, fontSize: font.subtitle, fontWeight: '700', marginVertical: spacing.sm },
  carryItem: { color: colors.textSecondary, fontSize: font.body, lineHeight: 26 },
  eventCard: { marginVertical: spacing.xs },
  eventHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  eventMinute: { color: colors.primary, fontSize: font.subtitle, fontWeight: '800' },
  eventCarbs: { color: colors.accent, fontSize: font.subtitle, fontWeight: '800' },
  eventInstruction: { color: colors.text, fontSize: font.body, marginTop: spacing.xs },
  eventReason: { color: colors.textMuted, fontSize: font.small, marginTop: spacing.xs, lineHeight: 20 },
  caffeine: { color: colors.accent, fontSize: font.small, marginTop: spacing.xs },
});
