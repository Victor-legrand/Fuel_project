import React, { useCallback, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect } from 'expo-router';
import { getDigestiveProfile } from '@/api/endpoints';
import { Card, Stat } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { DigestiveProfile } from '@/types';

export default function DigestiveProfileScreen() {
  const [profile, setProfile] = useState<DigestiveProfile | null>(null);

  useFocusEffect(
    useCallback(() => {
      getDigestiveProfile().then(setProfile).catch(() => {});
    }, []),
  );

  if (!profile) return <View style={styles.container} />;

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Card style={{ borderColor: colors.primary }}>
        <View style={styles.statsRow}>
          <Stat label="Score tolérance" value={`${Math.round(profile.carb_tolerance_score)}/100`} accent />
          <Stat
            label="Max bien toléré"
            value={
              profile.max_well_tolerated_carbs_per_hour
                ? `${profile.max_well_tolerated_carbs_per_hour} g/h`
                : '—'
            }
          />
        </View>
        {profile.recommended_next_carbs_per_hour !== null && (
          <View style={styles.recommendedBox}>
            <Text style={styles.recommendedLabel}>Prochaine cible conseillée</Text>
            <Text style={styles.recommendedValue}>{profile.recommended_next_carbs_per_hour} g/h</Text>
          </View>
        )}
      </Card>

      <Card>
        <Text style={styles.sectionTitle}>💡 Conseil</Text>
        <Text style={styles.body}>{profile.advice}</Text>
        <Text style={styles.meta}>
          Basé sur {profile.activities_analyzed} activité{profile.activities_analyzed > 1 ? 's' : ''} analysée
          {profile.activities_analyzed > 1 ? 's' : ''}.
        </Text>
      </Card>

      {profile.tolerated_products.length > 0 && (
        <Card>
          <Text style={styles.sectionTitle}>✅ Produits bien tolérés</Text>
          {profile.tolerated_products.map((name) => (
            <Text key={name} style={styles.productLine}>• {name}</Text>
          ))}
        </Card>
      )}

      {profile.problematic_products.length > 0 && (
        <Card style={{ borderColor: colors.danger }}>
          <Text style={styles.sectionTitle}>❌ Produits problématiques</Text>
          {profile.problematic_products.map((name) => (
            <Text key={name} style={styles.productLine}>• {name}</Text>
          ))}
        </Card>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  statsRow: { flexDirection: 'row' },
  recommendedBox: { alignItems: 'center', marginTop: spacing.md, padding: spacing.md, backgroundColor: colors.surfaceLight, borderRadius: 12 },
  recommendedLabel: { color: colors.textSecondary, fontSize: font.small },
  recommendedValue: { color: colors.primary, fontSize: font.title, fontWeight: '900' },
  sectionTitle: { color: colors.text, fontSize: font.subtitle, fontWeight: '700', marginBottom: spacing.sm },
  body: { color: colors.textSecondary, fontSize: font.body, lineHeight: 25 },
  meta: { color: colors.textMuted, fontSize: font.small, marginTop: spacing.sm },
  productLine: { color: colors.textSecondary, fontSize: font.body, lineHeight: 26 },
});
