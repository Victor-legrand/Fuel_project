import React, { useState } from 'react';
import { Alert, ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { updateProfile } from '@/api/endpoints';
import { Button, Input, Label, Segmented } from '@/components/ui';
import { useAuth } from '@/store/auth';
import { colors, spacing } from '@/theme';
import type { DigestiveTolerance, Goal, Level, NutritionPreference, Sport } from '@/types';

export default function ProfileSetup() {
  const refreshMe = useAuth((s) => s.refreshMe);
  const me = useAuth((s) => s.me);
  const p = me?.profile;

  const [age, setAge] = useState(p?.age?.toString() ?? '');
  const [sex, setSex] = useState<string | null>(p?.sex ?? null);
  const [weight, setWeight] = useState(p?.weight_kg?.toString() ?? '');
  const [height, setHeight] = useState(p?.height_cm?.toString() ?? '');
  const [sport, setSport] = useState<Sport>(p?.main_sport ?? 'running');
  const [level, setLevel] = useState<Level>(p?.level ?? 'intermediate');
  const [weeklyHours, setWeeklyHours] = useState(p?.weekly_hours?.toString() ?? '');
  const [goal, setGoal] = useState<Goal>(p?.goal ?? 'performance');
  const [tolerance, setTolerance] = useState<DigestiveTolerance>(p?.digestive_tolerance ?? 'medium');
  const [preference, setPreference] = useState<NutritionPreference>(p?.nutrition_preference ?? 'mixed');
  const [brands, setBrands] = useState(p?.preferred_brands.join(', ') ?? '');
  const [saving, setSaving] = useState(false);

  const save = async () => {
    setSaving(true);
    try {
      await updateProfile({
        age: age ? parseInt(age, 10) : null,
        sex,
        weight_kg: weight ? parseFloat(weight) : null,
        height_cm: height ? parseFloat(height) : null,
        main_sport: sport,
        level,
        weekly_hours: weeklyHours ? parseFloat(weeklyHours) : null,
        goal,
        digestive_tolerance: tolerance,
        nutrition_preference: preference,
        preferred_brands: brands.split(',').map((b) => b.trim()).filter(Boolean),
      });
      await refreshMe();
      router.replace('/(tabs)/dashboard');
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Sauvegarde impossible');
    } finally {
      setSaving(false);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Label>Âge</Label>
      <Input value={age} onChangeText={setAge} keyboardType="number-pad" placeholder="32" />
      <Label>Sexe (optionnel)</Label>
      <Segmented
        value={sex as 'M' | 'F' | 'autre' | null}
        onChange={(v) => setSex(v)}
        options={[
          { value: 'M', label: 'Homme' },
          { value: 'F', label: 'Femme' },
          { value: 'autre', label: 'Autre' },
        ]}
      />
      <Label>Poids (kg)</Label>
      <Input value={weight} onChangeText={setWeight} keyboardType="decimal-pad" placeholder="68" />
      <Label>Taille (cm)</Label>
      <Input value={height} onChangeText={setHeight} keyboardType="decimal-pad" placeholder="178" />

      <Label>Sport principal</Label>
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
      <Label>Niveau</Label>
      <Segmented
        value={level}
        onChange={setLevel}
        options={[
          { value: 'beginner', label: 'Débutant' },
          { value: 'intermediate', label: 'Intermédiaire' },
          { value: 'advanced', label: 'Avancé' },
          { value: 'elite', label: 'Élite' },
        ]}
      />
      <Label>Volume hebdomadaire (heures)</Label>
      <Input value={weeklyHours} onChangeText={setWeeklyHours} keyboardType="decimal-pad" placeholder="8" />
      <Label>Objectif principal</Label>
      <Segmented
        value={goal}
        onChange={setGoal}
        options={[
          { value: 'performance', label: 'Performance' },
          { value: 'ultra', label: 'Ultra' },
          { value: 'marathon', label: 'Marathon' },
          { value: 'trail', label: 'Trail' },
          { value: 'cycling', label: 'Cyclisme' },
          { value: 'maintenance', label: 'Maintien' },
        ]}
      />
      <Label>Tolérance digestive estimée</Label>
      <Segmented
        value={tolerance}
        onChange={setTolerance}
        options={[
          { value: 'low', label: 'Faible' },
          { value: 'medium', label: 'Moyenne' },
          { value: 'good', label: 'Bonne' },
          { value: 'very_good', label: 'Très bonne' },
        ]}
      />
      <Label>Préférence nutritionnelle</Label>
      <Segmented
        value={preference}
        onChange={setPreference}
        options={[
          { value: 'gels', label: 'Gels' },
          { value: 'drink', label: 'Boisson' },
          { value: 'bars', label: 'Barres' },
          { value: 'mixed', label: 'Mixte' },
        ]}
      />
      <Label>Marques préférées (séparées par des virgules)</Label>
      <Input value={brands} onChangeText={setBrands} placeholder="Maurten, SIS" />

      <View style={{ marginTop: spacing.lg }}>
        <Button title="Enregistrer mon profil" onPress={save} loading={saving} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg },
});
