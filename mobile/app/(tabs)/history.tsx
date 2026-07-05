import React, { useCallback, useState } from 'react';
import { FlatList, StyleSheet, Text, View } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import { getActivities } from '@/api/endpoints';
import { Button, Card } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { Activity } from '@/types';
import { sportLabel } from './dashboard';

const STATUS_LABEL: Record<Activity['status'], string> = {
  planned: '📋 Planifiée',
  in_progress: '🏃 En cours',
  completed: '✅ Terminée',
};

export default function History() {
  const [activities, setActivities] = useState<Activity[]>([]);

  useFocusEffect(
    useCallback(() => {
      getActivities().then(setActivities).catch(() => {});
    }, []),
  );

  return (
    <FlatList
      style={styles.container}
      data={activities}
      keyExtractor={(a) => String(a.id)}
      ListEmptyComponent={<Text style={styles.empty}>Aucune activité pour l'instant.</Text>}
      renderItem={({ item }) => (
        <Card>
          <View style={styles.row}>
            <Text style={styles.title}>{sportLabel(item.sport)}</Text>
            <Text style={styles.status}>{STATUS_LABEL[item.status]}</Text>
          </View>
          <Text style={styles.meta}>
            {Math.floor(item.planned_duration_min / 60)}h
            {(item.planned_duration_min % 60).toString().padStart(2, '0')}
            {item.planned_distance_km ? ` · ${item.planned_distance_km} km` : ''}
            {item.elevation_gain_m ? ` · ${item.elevation_gain_m} m D+` : ''}
          </Text>
          {item.status === 'planned' && (
            <Button title="Voir la recommandation" variant="secondary" onPress={() => router.push(`/activity/${item.id}/recommendation`)} />
          )}
          {item.status === 'in_progress' && (
            <Button title="Reprendre" onPress={() => router.push(`/activity/${item.id}/live`)} />
          )}
        </Card>
      )}
    />
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  title: { color: colors.text, fontSize: font.subtitle, fontWeight: '700' },
  status: { color: colors.textSecondary, fontSize: font.small },
  meta: { color: colors.textSecondary, fontSize: font.body, marginVertical: spacing.sm },
  empty: { color: colors.textMuted, fontSize: font.body, textAlign: 'center', marginTop: spacing.xl },
});
