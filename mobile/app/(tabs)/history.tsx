import React, { useCallback, useState } from 'react';
import { Alert, FlatList, StyleSheet, Text, View } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import * as DocumentPicker from 'expo-document-picker';
import { getActivities, importGPX } from '@/api/endpoints';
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

  const refresh = useCallback(() => {
    getActivities().then(setActivities).catch(() => {});
  }, []);

  useFocusEffect(refresh);

  const pickAndImportGPX = async () => {
    const picked = await DocumentPicker.getDocumentAsync({
      type: ['application/gpx+xml', 'application/octet-stream', '*/*'],
      copyToCacheDirectory: true,
    });
    if (picked.canceled || !picked.assets?.[0]) return;
    const asset = picked.assets[0];
    try {
      const result = await importGPX(asset.uri, asset.name ?? 'trace.gpx', 'running');
      Alert.alert('Import GPX', result.message);
      refresh();
    } catch (error) {
      Alert.alert('Import GPX', error instanceof Error ? error.message : 'Import impossible');
    }
  };

  return (
    <FlatList
      style={styles.container}
      data={activities}
      keyExtractor={(a) => String(a.id)}
      ListHeaderComponent={
        <Button title="📂 Importer un fichier GPX" variant="secondary" onPress={pickAndImportGPX} />
      }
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
            {item.source !== 'manual' ? ` · ${item.source === 'strava' ? '🟠 Strava' : '📂 GPX'}` : ''}
          </Text>
          {item.status === 'planned' && (
            <Button title="Voir la recommandation" variant="secondary" onPress={() => router.push(`/activity/${item.id}/recommendation`)} />
          )}
          {item.status === 'in_progress' && (
            <Button title="Reprendre" onPress={() => router.push(`/activity/${item.id}/live`)} />
          )}
          {item.status === 'completed' && (
            <Button title="📊 Voir le bilan" variant="secondary" onPress={() => router.push(`/activity/${item.id}/summary`)} />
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
