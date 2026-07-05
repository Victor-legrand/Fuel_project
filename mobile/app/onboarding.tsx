import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { Button } from '@/components/ui';
import { colors, font, spacing } from '@/theme';

export default function Onboarding() {
  return (
    <View style={styles.container}>
      <View style={styles.hero}>
        <Text style={styles.logo}>⚡ FuelPilot</Text>
        <Text style={styles.tagline}>Ton copilote nutrition pour l'endurance</Text>
        <Text style={styles.pitch}>
          Plan de glucides personnalisé, rappels pendant l'effort, et un profil
          digestif qui apprend de chaque sortie.
        </Text>
      </View>
      <View style={styles.actions}>
        <Button title="Créer mon compte" onPress={() => router.push('/(auth)/register')} />
        <Button
          title="J'ai déjà un compte"
          variant="secondary"
          onPress={() => router.push('/(auth)/login')}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg, justifyContent: 'space-between' },
  hero: { flex: 1, justifyContent: 'center' },
  logo: { color: colors.text, fontSize: font.hero, fontWeight: '900', textAlign: 'center' },
  tagline: { color: colors.primary, fontSize: font.subtitle, fontWeight: '700', textAlign: 'center', marginTop: spacing.md },
  pitch: { color: colors.textSecondary, fontSize: font.body, textAlign: 'center', marginTop: spacing.lg, lineHeight: 26 },
  actions: { paddingBottom: spacing.xl },
});
