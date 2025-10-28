import React from 'react';
import { View, Text, StyleSheet } from 'react-native';

export default function SafeBootScreen() {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>Safe Boot</Text>
      <Text style={styles.subtitle}>Use the header buttons above to switch screens.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0b1220', alignItems: 'center', justifyContent: 'center' },
  title: { color: '#e5e7eb', fontSize: 22, fontWeight: '700' },
  subtitle: { color: '#9ca3af', marginTop: 8, marginBottom: 16 },
});


