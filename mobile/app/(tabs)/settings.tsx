import React, { useCallback, useState } from 'react';
import { Alert, Linking, ScrollView, StyleSheet, Text } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import {
  getIntegrationsStatus,
  getStravaAuthorizeUrl,
  importStravaActivities,
} from '@/api/endpoints';
import { Button, Card } from '@/components/ui';
import { useAuth } from '@/store/auth';
import { colors, font, spacing } from '@/theme';
import type { IntegrationStatus } from '@/types';

export default function Settings() {
  const { me, signOut } = useAuth();
  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([]);
  const [importing, setImporting] = useState(false);

  const refresh = useCallback(() => {
    getIntegrationsStatus().then(setIntegrations).catch(() => {});
  }, []);

  useFocusEffect(refresh);

  const connectStrava = async () => {
    try {
      const { authorize_url } = await getStravaAuthorizeUrl();
      // Ouvre Strava dans le navigateur ; le callback backend termine la connexion.
      await Linking.openURL(authorize_url);
    } catch (error) {
      Alert.alert('Strava', error instanceof Error ? error.message : 'Connexion impossible');
    }
  };

  const runStravaImport = async () => {
    setImporting(true);
    try {
      const result = await importStravaActivities();
      Alert.alert('Import Strava', result.message);
    } catch (error) {
      Alert.alert('Import Strava', error instanceof Error ? error.message : 'Import impossible');
    } finally {
      setImporting(false);
    }
  };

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
              {integration.display_name}
              {integration.status === 'connected'
                ? ' — ✅ connecté'
                : integration.available_in_mvp
                  ? ' — disponible'
                  : ' — à venir'}
            </Text>
            <Text style={styles.note}>{integration.note}</Text>
            {integration.provider === 'strava' && integration.status !== 'connected' && (
              <Button title="Connecter Strava" variant="secondary" onPress={connectStrava} />
            )}
            {integration.provider === 'strava' && integration.status === 'connected' && (
              <Button
                title="Importer mes activités"
                variant="secondary"
                onPress={runStravaImport}
                loading={importing}
              />
            )}
          </Card>
        ))}
        <Button title="↻ Actualiser le statut" variant="ghost" onPress={refresh} />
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
