import React, { useState } from 'react';
import { Alert, ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { createProduct } from '@/api/endpoints';
import { Button, Input, Label, Segmented } from '@/components/ui';
import { colors, spacing } from '@/theme';
import type { Product } from '@/types';

/** Ajout d'un produit perso (gel maison, marque absente de la bibliothèque…). */
export default function NewProduct() {
  const [name, setName] = useState('');
  const [brand, setBrand] = useState('');
  const [type, setType] = useState<Product['type']>('gel');
  const [carbs, setCarbs] = useState('');
  const [caffeine, setCaffeine] = useState('');
  const [sodium, setSodium] = useState('');
  const [water, setWater] = useState('');
  const [tags, setTags] = useState('');
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    setSaving(true);
    try {
      await createProduct({
        name: name.trim(),
        brand: brand.trim() || 'Perso',
        type,
        carbs_g: parseFloat(carbs),
        caffeine_mg: caffeine ? parseFloat(caffeine) : 0,
        sodium_mg: sodium ? parseFloat(sodium) : 0,
        water_ml_recommended: water ? parseFloat(water) : 0,
        texture: null,
        tags: tags.split(',').map((t) => t.trim()).filter(Boolean),
      });
      router.back();
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Création impossible');
    } finally {
      setSaving(false);
    }
  };

  const valid = name.trim().length > 0 && parseFloat(carbs) > 0;

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Label>Nom du produit *</Label>
      <Input value={name} onChangeText={setName} placeholder="Gel maison miel-sel" />
      <Label>Marque</Label>
      <Input value={brand} onChangeText={setBrand} placeholder="DIY, Decathlon, Overstim…" />
      <Label>Type</Label>
      <Segmented
        value={type}
        onChange={setType}
        options={[
          { value: 'gel', label: 'Gel' },
          { value: 'drink', label: 'Boisson' },
          { value: 'bar', label: 'Barre' },
          { value: 'puree', label: 'Compote' },
          { value: 'real_food', label: 'Ravito' },
        ]}
      />
      <Label>Glucides par unité (g) *</Label>
      <Input value={carbs} onChangeText={setCarbs} keyboardType="decimal-pad" placeholder="25" />
      <Label>Caféine (mg)</Label>
      <Input value={caffeine} onChangeText={setCaffeine} keyboardType="decimal-pad" placeholder="0" />
      <Label>Sodium (mg)</Label>
      <Input value={sodium} onChangeText={setSodium} keyboardType="decimal-pad" placeholder="50" />
      <Label>Eau recommandée avec la prise (ml)</Label>
      <Input value={water} onChangeText={setWater} keyboardType="decimal-pad" placeholder="100" />
      <Label>Tags (séparés par des virgules)</Label>
      <Input value={tags} onChangeText={setTags} placeholder="vegan, sans_gluten, cafeine" />

      <View style={{ marginTop: spacing.lg }}>
        <Button title="Ajouter à ma bibliothèque" onPress={submit} loading={saving} disabled={!valid} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg },
});
