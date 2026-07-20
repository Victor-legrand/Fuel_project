/** Bilan post-activité : plan prévu vs prises réelles. */

import React, { useCallback, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useLocalSearchParams } from 'expo-router';
import { getActivitySummary } from '@/api/endpoints';
import { Card, Stat } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { ActivitySummary } from '@/types';

export default function Summary() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [summary, setSummary] = useState<ActivitySummary | null>(null);

  useFocusEffect(
    useCallback(() => {
      getActivitySummary(Number(id)).then(setSummary).catch(() => {});
    }, [id]),
  );

  if (!summary) return <View style={styles.container} />;

  const adherenceColor =
    summary.adherence_pct === null
      ? colors.textMuted
      : summary.adherence_pct >= 90
        ? colors.primary
        : summary.adherence_pct >= 70
          ? colors.accent
          : colors.danger;

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      {summary.adherence_pct !== null && (
        <Card style={{ borderColor: adherenceColor, alignItems: 'center' }}>
          <Text style={[styles.adherence, { color: adherenceColor }]}>
            {summary.adherence_pct}%
          </Text>
          <Text style={styles.adherenceLabel}>du plan glucidique réalisé</Text>
        </Card>
      )}

      <Card>
        <Text style={styles.sectionTitle}>Prévu vs réel</Text>
        <View style={styles.statsRow}>
          <Stat
            label="prévu"
            value={summary.planned_total_carbs !== null ? `${summary.planned_total_carbs} g` : '—'}
          />
          <Stat label="pris" value={`${summary.actual_total_carbs} g`} accent />
        </View>
        <View style={styles.statsRow}>
          <Stat
            label="cible g/h"
            value={
              summary.planned_carbs_per_hour !== null ? `${summary.planned_carbs_per_hour}` : '—'
            }
          />
          <Stat
            label="réel g/h"
            value={summary.actual_carbs_per_hour !== null ? `${summary.actual_carbs_per_hour}` : '—'}
            accent
          />
        </View>
      </Card>

      <Card>
        <Text style={styles.sectionTitle}>Prises</Text>
        <Text style={styles.line}>✅ Confirmées : {summary.events_taken} / {summary.planned_events}</Text>
        <Text style={styles.line}>⏱ Reportées : {summary.events_delayed}</Text>
        <Text style={styles.line}>❌ Ignorées : {summary.events_skipped}</Text>
        <Text style={styles.line}>✋ Manuelles : {summary.manual_intakes}</Text>
        <Text style={styles.line}>⏳ Durée retenue : {Math.floor(summary.duration_min / 60)}h
          {(summary.duration_min % 60).toString().padStart(2, '0')}</Text>
      </Card>

      <Card style={{ borderColor: colors.primary }}>
        <Text style={styles.sectionTitle}>💡 Analyse</Text>
        <Text style={styles.verdict}>{summary.verdict}</Text>
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  adherence: { fontSize: 56, fontWeight: '900' },
  adherenceLabel: { color: colors.textSecondary, fontSize: font.small },
  sectionTitle: { color: colors.text, fontSize: font.subtitle, fontWeight: '700', marginBottom: spacing.sm },
  statsRow: { flexDirection: 'row', marginVertical: spacing.xs },
  line: { color: colors.textSecondary, fontSize: font.body, lineHeight: 28 },
  verdict: { color: colors.text, fontSize: font.body, lineHeight: 25 },
});
