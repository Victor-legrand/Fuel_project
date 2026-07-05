import React, { useCallback, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import { getActivities, getDigestiveProfile } from '@/api/endpoints';
import { Button, Card, Stat } from '@/components/ui';
import { useAuth } from '@/store/auth';
import { colors, font, spacing } from '@/theme';
import type { Activity, DigestiveProfile } from '@/types';

export default function Dashboard() {
  const me = useAuth((s) => s.me);
  const [activities, setActivities] = useState<Activity[]>([]);
  const [digestive, setDigestive] = useState<DigestiveProfile | null>(null);

  useFocusEffect(
    useCallback(() => {
      getActivities().then(setActivities).catch(() => {});
      getDigestiveProfile().then(setDigestive).catch(() => {});
    }, []),
  );

  const inProgress = activities.find((a) => a.status === 'in_progress');
  const upcoming = activities.filter((a) => a.status === 'planned').slice(0, 3);

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Text style={styles.greeting}>Salut {me?.email.split('@')[0]} 👋</Text>

      {inProgress && (
        <Card style={{ borderColor: colors.primary }}>
          <Text style={styles.cardTitle}>🏃 Activité en cours</Text>
          <Button title="Reprendre le suivi" onPress={() => router.push(`/activity/${inProgress.id}/live`)} />
        </Card>
      )}

      <Button title="＋ Préparer une activité" onPress={() => router.push('/activity/new')} />

      {digestive && digestive.activities_analyzed > 0 && (
        <Card>
          <Text style={styles.cardTitle}>Profil digestif</Text>
          <View style={styles.statsRow}>
            <Stat label="Score tolérance" value={`${Math.round(digestive.carb_tolerance_score)}`} accent />
            <Stat
              label="Max toléré"
              value={digestive.max_well_tolerated_carbs_per_hour ? `${digestive.max_well_tolerated_carbs_per_hour} g/h` : '—'}
            />
          </View>
          <Text style={styles.advice}>{digestive.advice}</Text>
          <Button title="Voir mon profil digestif" variant="secondary" onPress={() => router.push('/digestive-profile')} />
        </Card>
      )}

      {upcoming.length > 0 && (
        <Card>
          <Text style={styles.cardTitle}>Activités planifiées</Text>
          {upcoming.map((a) => (
            <View key={a.id} style={styles.activityRow}>
              <Text style={styles.activityText}>
                {sportLabel(a.sport)} · {Math.floor(a.planned_duration_min / 60)}h
                {(a.planned_duration_min % 60).toString().padStart(2, '0')}
              </Text>
              <Button title="Ouvrir" variant="secondary" onPress={() => router.push(`/activity/${a.id}/recommendation`)} />
            </View>
          ))}
        </Card>
      )}
    </ScrollView>
  );
}

export function sportLabel(sport: string): string {
  return (
    { running: '🏃 Course', trail: '⛰️ Trail', cycling: '🚴 Vélo', gravel: '🚵 Gravel', triathlon: '🏊 Triathlon' }[
      sport
    ] ?? sport
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  greeting: { color: colors.text, fontSize: font.title, fontWeight: '800', marginVertical: spacing.md },
  cardTitle: { color: colors.text, fontSize: font.subtitle, fontWeight: '700', marginBottom: spacing.sm },
  statsRow: { flexDirection: 'row', marginVertical: spacing.sm },
  advice: { color: colors.textSecondary, fontSize: font.body, marginVertical: spacing.sm, lineHeight: 24 },
  activityRow: {
    flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center',
    paddingVertical: spacing.sm, borderBottomWidth: 1, borderBottomColor: colors.border,
  },
  activityText: { color: colors.text, fontSize: font.body },
});
