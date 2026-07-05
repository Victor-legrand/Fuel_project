import React from 'react';
import { ActivityIndicator, View } from 'react-native';
import { Redirect } from 'expo-router';
import { useAuth } from '@/store/auth';
import { colors } from '@/theme';

/** Aiguillage : session existante -> dashboard, sinon onboarding. */
export default function Index() {
  const { me, loading } = useAuth();

  if (loading) {
    return (
      <View style={{ flex: 1, justifyContent: 'center', backgroundColor: colors.background }}>
        <ActivityIndicator color={colors.primary} size="large" />
      </View>
    );
  }
  if (!me) return <Redirect href="/onboarding" />;
  return <Redirect href="/(tabs)/dashboard" />;
}
