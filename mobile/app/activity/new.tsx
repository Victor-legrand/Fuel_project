import React, { useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';
import { router } from 'expo-router';
import { createActivity, generatePlan } from '@/api/endpoints';
import { Button, Input, Label, Segmented } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { ActivityGoal, Intensity, Sport } from '@/types';

export default function NewActivity() {
  const [sport, setSport] = useState<Sport>('running');
  const [hours, setHours] = useState('2');
  const [minutes, setMinutes] = useState('0');
  const [distance, setDistance] = useState('');
  const [elevation, setElevation] = useState('');
  const [intensity, setIntensity] = useState<Intensity>('moderate');
  const [temperature, setTemperature] = useState('');
  const [humidity, setHumidity] = useState('');
  const [goal, setGoal] = useState<ActivityGoal>('training');
  const [aidStations, setAidStations] = useState(false);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    const duration = parseInt(hours || '0', 10) * 60 + parseInt(minutes || '0', 10);
    if (duration <= 0) {
      Alert.alert('Durée invalide', 'Indique une durée prévue.');
      return;
    }
    setLoading(true);
    try {
      const activity = await createActivity({
        sport,
        planned_duration_min: duration,
        planned_distance_km: distance ? parseFloat(distance) : null,
        elevation_gain_m: elevation ? parseFloat(elevation) : null,
        intensity,
        temperature_c: temperature ? parseFloat(temperature) : null,
        humidity_pct: humidity ? parseFloat(humidity) : null,
        goal,
        has_aid_stations: aidStations,
      });
      // Génère directement la recommandation + le plan.
      await generatePlan(activity.id);
      router.replace(`/activity/${activity.id}/recommendation`);
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Création impossible');
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Label>Sport</Label>
      <Segmented
        value={sport}
        onChange={setSport}
        options={[
          { value: 'running', label: 'Course' },
          { value: 'trail', label: 'Trail' },
          { value: 'cycling', label: 'Vélo' },
          { value: 'gravel', label: 'Gravel' },
          { value: 'triathlon', label: 'Triathlon' },
        ]}
      />
      <Label>Durée prévue</Label>
      <View style={styles.durationRow}>
        <View style={{ flex: 1 }}>
          <Input value={hours} onChangeText={setHours} keyboardType="number-pad" placeholder="2" />
        </View>
        <Text style={styles.durationSeparator}>h</Text>
        <View style={{ flex: 1 }}>
          <Input value={minutes} onChangeText={setMinutes} keyboardType="number-pad" placeholder="30" />
        </View>
        <Text style={styles.durationSeparator}>min</Text>
      </View>
      <Label>Distance prévue (km, optionnel)</Label>
      <Input value={distance} onChangeText={setDistance} keyboardType="decimal-pad" placeholder="25" />
      <Label>Dénivelé positif (m, optionnel)</Label>
      <Input value={elevation} onChangeText={setElevation} keyboardType="number-pad" placeholder="800" />
      <Label>Intensité prévue</Label>
      <Segmented
        value={intensity}
        onChange={setIntensity}
        options={[
          { value: 'easy', label: 'Facile' },
          { value: 'moderate', label: 'Modérée' },
          { value: 'race', label: 'Course' },
          { value: 'competition', label: 'Compétition' },
        ]}
      />
      <Label>Température estimée (°C, optionnel)</Label>
      <Input value={temperature} onChangeText={setTemperature} keyboardType="numbers-and-punctuation" placeholder="18" />
      <Label>Humidité (%, optionnel)</Label>
      <Input value={humidity} onChangeText={setHumidity} keyboardType="number-pad" placeholder="60" />
      <Label>Objectif</Label>
      <Segmented
        value={goal}
        onChange={setGoal}
        options={[
          { value: 'training', label: 'Entraînement' },
          { value: 'long_run', label: 'Sortie longue' },
          { value: 'race', label: 'Course' },
          { value: 'nutrition_test', label: 'Test nutrition' },
        ]}
      />
      <View style={styles.switchRow}>
        <Text style={styles.switchLabel}>Ravitaillements sur le parcours</Text>
        <Switch value={aidStations} onValueChange={setAidStations} trackColor={{ true: colors.primaryDark }} />
      </View>

      <View style={{ marginTop: spacing.lg }}>
        <Button title="Générer ma stratégie nutrition" onPress={submit} loading={loading} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg },
  durationRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  durationSeparator: { color: colors.textSecondary, fontSize: font.body },
  switchRow: {
    flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center',
    marginTop: spacing.lg, backgroundColor: colors.surface, padding: spacing.md, borderRadius: 12,
  },
  switchLabel: { color: colors.text, fontSize: font.body, flex: 1 },
});
