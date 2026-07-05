import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { generatePlan, getPlan } from '@/api/endpoints';
import { Button, Card, Stat } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { FuelingPlan } from '@/types';

export default function Recommendation() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const activityId = Number(id);
  const [plan, setPlan] = useState<FuelingPlan | null>(null);

  useEffect(() => {
    // Charge le plan existant, sinon le génère.
    getPlan(activityId)
      .then(setPlan)
      .catch(() => generatePlan(activityId).then(setPlan).catch(() => {}));
  }, [activityId]);

  if (!plan) return <View style={styles.container} />;

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Card style={{ borderColor: colors.primary }}>
        <View style={styles.statsRow}>
          <Stat label="g/h cible" value={`${plan.carbs_per_hour}`} accent />
          <Stat label="total" value={`${plan.total_carbs} g`} />
          <Stat label="prises" value={`${plan.events.length}`} />
        </View>
      </Card>

      <Card>
        <Text style={styles.sectionTitle}>Pourquoi cette cible ?</Text>
        <Text style={styles.body}>{plan.explanation}</Text>
      </Card>

      <Card>
        <Text style={styles.sectionTitle}>💧 Hydratation</Text>
        <Text style={styles.body}>{plan.hydration_note}</Text>
        <Text style={styles.sectionTitle}>🧂 Sodium</Text>
        <Text style={styles.body}>{plan.sodium_note}</Text>
      </Card>

      {plan.warnings.length > 0 && (
        <Card style={{ borderColor: colors.accent }}>
          <Text style={styles.sectionTitle}>⚠️ À surveiller</Text>
          {plan.warnings.map((warning, index) => (
            <Text key={index} style={styles.warning}>• {warning}</Text>
          ))}
        </Card>
      )}

      <Button title="Voir le plan détaillé" onPress={() => router.push(`/activity/${activityId}/plan`)} />
      <Button
        title="Regénérer"
        variant="secondary"
        onPress={() => generatePlan(activityId).then(setPlan).catch(() => {})}
      />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  statsRow: { flexDirection: 'row' },
  sectionTitle: { color: colors.text, fontSize: font.subtitle, fontWeight: '700', marginTop: spacing.sm, marginBottom: spacing.xs },
  body: { color: colors.textSecondary, fontSize: font.body, lineHeight: 25 },
  warning: { color: colors.accent, fontSize: font.body, lineHeight: 25, marginTop: spacing.xs },
});
