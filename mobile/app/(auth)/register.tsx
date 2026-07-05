import React, { useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { Button, Input, Label } from '@/components/ui';
import { useAuth } from '@/store/auth';
import { colors, font, spacing } from '@/theme';

export default function Register() {
  const signUp = useAuth((s) => s.signUp);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setLoading(true);
    try {
      await signUp(email.trim(), password);
      // Après l'inscription, on complète le profil athlète.
      router.replace('/profile-setup');
    } catch (error) {
      Alert.alert('Inscription impossible', error instanceof Error ? error.message : 'Erreur inconnue');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Label>Email</Label>
      <Input value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" placeholder="toi@exemple.com" />
      <Label>Mot de passe (8 caractères min.)</Label>
      <Input value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••••" />
      <View style={{ marginTop: spacing.lg }}>
        <Button
          title="Créer mon compte"
          onPress={submit}
          loading={loading}
          disabled={!email || password.length < 8}
        />
      </View>
      <Text style={styles.hint}>Étape suivante : ton profil athlète (2 min).</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, padding: spacing.lg },
  hint: { color: colors.textMuted, fontSize: font.small, textAlign: 'center', marginTop: spacing.md },
});
