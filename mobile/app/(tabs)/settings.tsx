import React, { useCallback, useState } from 'react';
import { ScrollView, StyleSheet, Text } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import { getIntegrationsStatus } from '@/api/endpoints';
import { Button, Card } from '@/components/ui';
import { useAuth } from '@/store/auth';
import { colors, font, spacing } from '@/theme';
import type { IntegrationStatus } from '@/types';

export default function Settings() {
  const { me, signOut } = useAuth();
  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([]);

  useFocusEffect(
    useCallback(() => {
      getIntegrationsStatus().then(setIntegrations).catch(() => {});
    }, []),
  );

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: spacing.xl }}>
      <Card>
        <Text style={styles.sectionTitle}>Compte</Text>
        <Text style={styles.body}>{me?.email}</Text>
        <Button title="Modifier mon profil athlète" variant="secondary" onPress={() => router.push('/profile-setup')} />
        <Button
          title="Se déconnecter"
          variant="danger"
          onPress={async () => {
            await signOut();
            router.replace('/onboarding');
          }}
        />
      </Card>

      <Card>
        <Text style={styles.sectionTitle}>Montres & plateformes</Text>
        {integrations.map((integration) => (
          <Card key={integration.provider} style={{ backgroundColor: colors.surfaceLight }}>
            <Text style={styles.integrationName}>
              {integration.display_name} — {integration.available_in_mvp ? 'disponible' : 'à venir'}
            </Text>
            <Text style={styles.note}>{integration.note}</Text>
          </Card>
        ))}
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.md },
  sectionTitle: { color: colors.text, fontSize: font.subtitle, fontWeight: '700', marginBottom: spacing.sm },
  body: { color: colors.textSecondary, fontSize: font.body, marginBottom: spacing.sm },
  integrationName: { color: colors.text, fontSize: font.body, fontWeight: '600' },
  note: { color: colors.textMuted, fontSize: font.small, marginTop: spacing.xs, lineHeight: 20 },
});
