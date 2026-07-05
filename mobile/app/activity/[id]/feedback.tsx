import React, { useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { getPlan, submitFeedback } from '@/api/endpoints';
import { Button, Input, Label, Segmented } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { GIDistress } from '@/types';

const SCALE = [1, 2, 3, 4, 5].map((n) => ({ value: String(n) as '1', label: String(n) }));

export default function Feedback() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const activityId = Number(id);

  const [energy, setEnergy] = useState('3');
  const [hunger, setHunger] = useState('2');
  const [giDistress, setGiDistress] = useState<GIDistress>('none');
  const [nausea, setNausea] = useState(false);
  const [cramps, setCramps] = useState(false);
  const [bonk, setBonk] = useState(false);
  const [productNames, setProductNames] = useState<string[]>([]);
  const [wellTolerated, setWellTolerated] = useState<string[]>([]);
  const [poorlyTolerated, setPoorlyTolerated] = useState<string[]>([]);
  const [comments, setComments] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    // Les produits du plan servent de liste pour le tri toléré / mal toléré.
    getPlan(activityId)
      .then((plan) => setProductNames([...new Set(plan.events.map((e) => e.product_name))]))
      .catch(() => {});
  }, [activityId]);

  const toggle = (name: string, list: string[], setList: (l: string[]) => void, other: string[], setOther: (l: string[]) => void) => {
    if (list.includes(name)) setList(list.filter((n) => n !== name));
    else {
      setList([...list, name]);
      setOther(other.filter((n) => n !== name)); // exclusif
    }
  };

  const submit = async () => {
    setSaving(true);
    try {
      await submitFeedback(activityId, {
        energy: parseInt(energy, 10),
        hunger: parseInt(hunger, 10),
        gi_distress: giDistress,
        nausea,
        cramps,
        bonk,
        well_tolerated_products: wellTolerated,
        poorly_tolerated_products: poorlyTolerated,
        comments: comments || null,
      });
      Alert.alert('Merci !', 'Ton profil digestif a été mis à jour.', [
        { text: 'OK', onPress: () => router.replace('/(tabs)/dashboard') },
      ]);
    } catch (error) {
      Alert.alert('Erreur', error instanceof Error ? error.message : 'Envoi impossible');
    } finally {
      setSaving(false);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Label>Énergie ressentie (1 = vide, 5 = très bien)</Label>
      <Segmented value={energy as '1'} onChange={setEnergy} options={SCALE} />
      <Label>Faim pendant l'effort (1 = aucune, 5 = très faim)</Label>
      <Segmented value={hunger as '1'} onChange={setHunger} options={SCALE} />
      <Label>Troubles digestifs</Label>
      <Segmented
        value={giDistress}
        onChange={setGiDistress}
        options={[
          { value: 'none', label: 'Aucun' },
          { value: 'light', label: 'Léger' },
          { value: 'moderate', label: 'Moyen' },
          { value: 'severe', label: 'Fort' },
        ]}
      />

      {(
        [
          ['Nausées', nausea, setNausea],
          ['Crampes', cramps, setCramps],
          ['Coup de mou', bonk, setBonk],
        ] as const
      ).map(([label, value, setter]) => (
        <View key={label} style={styles.switchRow}>
          <Text style={styles.switchLabel}>{label}</Text>
          <Switch value={value} onValueChange={setter} trackColor={{ true: colors.primaryDark }} />
        </View>
      ))}

      {productNames.length > 0 && (
        <>
          <Label>Produits bien tolérés ✅</Label>
          <Segmented
            value={null}
            onChange={(name) => toggle(name, wellTolerated, setWellTolerated, poorlyTolerated, setPoorlyTolerated)}
            options={productNames.map((n) => ({
              value: n,
              label: `${wellTolerated.includes(n) ? '✅ ' : ''}${n}`,
            }))}
          />
          <Label>Produits mal tolérés ❌</Label>
          <Segmented
            value={null}
            onChange={(name) => toggle(name, poorlyTolerated, setPoorlyTolerated, wellTolerated, setWellTolerated)}
            options={productNames.map((n) => ({
              value: n,
              label: `${poorlyTolerated.includes(n) ? '❌ ' : ''}${n}`,
            }))}
          />
        </>
      )}

      <Label>Commentaires libres</Label>
      <Input
        value={comments}
        onChangeText={setComments}
        placeholder="Sensations, contexte, météo réelle…"
        multiline
        numberOfLines={4}
        style={styles.comments}
      />

      <View style={{ marginTop: spacing.lg }}>
        <Button title="Envoyer mon feedback" onPress={submit} loading={saving} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg },
  switchRow: {
    flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center',
    marginTop: spacing.md, backgroundColor: colors.surface, padding: spacing.md, borderRadius: 12,
  },
  switchLabel: { color: colors.text, fontSize: font.body },
  comments: {
    backgroundColor: colors.surfaceLight, color: colors.text, borderRadius: 12,
    borderWidth: 1, borderColor: colors.border, padding: spacing.md,
    fontSize: font.body, minHeight: 110, textAlignVertical: 'top',
  },
});
