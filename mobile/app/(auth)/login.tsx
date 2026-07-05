import React, { useState } from 'react';
import { Alert, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { Button, Input, Label } from '@/components/ui';
import { useAuth } from '@/store/auth';
import { colors, spacing } from '@/theme';

export default function Login() {
  const signIn = useAuth((s) => s.signIn);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setLoading(true);
    try {
      await signIn(email.trim(), password);
      router.replace('/(tabs)/dashboard');
    } catch (error) {
      Alert.alert('Connexion impossible', error instanceof Error ? error.message : 'Erreur inconnue');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Label>Email</Label>
      <Input value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" placeholder="toi@exemple.com" />
      <Label>Mot de passe</Label>
      <Input value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••••" />
      <View style={{ marginTop: spacing.lg }}>
        <Button title="Se connecter" onPress={submit} loading={loading} disabled={!email || !password} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg },
});
