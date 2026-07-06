import React, { useCallback, useState } from 'react';
import { FlatList, StyleSheet, Text, View } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import { getProducts } from '@/api/endpoints';
import { Button, Card } from '@/components/ui';
import { colors, font, spacing } from '@/theme';
import type { Product } from '@/types';

const TYPE_LABEL: Record<Product['type'], string> = {
  gel: '🟡 Gel',
  drink: '🔵 Boisson',
  bar: '🟤 Barre',
  puree: '🟢 Compote',
  real_food: '🍌 Ravito',
};

export default function Products() {
  const [products, setProducts] = useState<Product[]>([]);

  useFocusEffect(
    useCallback(() => {
      getProducts().then(setProducts).catch(() => {});
    }, []),
  );

  return (
    <FlatList
      style={styles.container}
      data={products}
      keyExtractor={(p) => String(p.id)}
      ListHeaderComponent={
        <Button
          title="＋ Ajouter mon produit"
          variant="secondary"
          onPress={() => router.push('/product/new')}
        />
      }
      renderItem={({ item }) => (
        <Card>
          <View style={styles.row}>
            <Text style={styles.name}>
              {item.brand} {item.name}
              {item.created_by_user_id != null && <Text style={styles.badge}>  · Perso</Text>}
            </Text>
            <Text style={styles.carbs}>{item.carbs_g} g</Text>
          </View>
          <Text style={styles.meta}>
            {TYPE_LABEL[item.type]}
            {item.caffeine_mg > 0 ? ` · ☕ ${item.caffeine_mg} mg` : ''}
            {item.sodium_mg > 0 ? ` · 🧂 ${item.sodium_mg} mg` : ''}
            {item.water_ml_recommended > 0 ? ` · 💧 ${item.water_ml_recommended} ml` : ''}
          </Text>
          {item.tags.length > 0 && <Text style={styles.tags}>{item.tags.join(' · ')}</Text>}
        </Card>
      )}
    />
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  name: { color: colors.text, fontSize: font.body, fontWeight: '700', flex: 1, marginRight: spacing.sm },
  carbs: { color: colors.accent, fontSize: font.subtitle, fontWeight: '800' },
  meta: { color: colors.textSecondary, fontSize: font.small, marginTop: spacing.xs },
  tags: { color: colors.textMuted, fontSize: font.small, marginTop: spacing.xs },
  badge: { color: colors.primary, fontSize: font.small, fontWeight: '700' },
});
