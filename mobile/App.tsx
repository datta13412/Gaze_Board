import React from 'react';
import { Platform, View, TouchableOpacity, Text, StyleSheet } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import CalibrationScreen from './src/screens/CalibrationScreen';
import KeyboardScreen from './src/screens/KeyboardScreen';
import GazeTestScreen from './src/screens/GazeTestScreen';
import SafeBootScreen from './src/screens/SafeBootScreen';
import GlobalErrorBoundary from './src/components/GlobalErrorBoundary';
import { GazeProvider } from './src/context/GazeContext';

type RouteKey = 'SafeBoot' | 'Calibration' | 'Keyboard' | 'GazeTest';

export default function App() {
  const [route, setRoute] = React.useState<RouteKey>('SafeBoot');
  const Header = (
    <View style={styles.header}>
      <TouchableOpacity style={styles.hBtn} onPress={() => setRoute('SafeBoot')}><Text style={styles.hTxt}>SafeBoot</Text></TouchableOpacity>
      <TouchableOpacity style={styles.hBtn} onPress={() => setRoute('Calibration')}><Text style={styles.hTxt}>Calibration</Text></TouchableOpacity>
      <TouchableOpacity style={styles.hBtn} onPress={() => setRoute('Keyboard')}><Text style={styles.hTxt}>Keyboard</Text></TouchableOpacity>
      <TouchableOpacity style={styles.hBtn} onPress={() => setRoute('GazeTest')}><Text style={styles.hTxt}>GazeTest</Text></TouchableOpacity>
    </View>
  );

  return (
    <GlobalErrorBoundary>
      <GazeProvider>
        {Header}
        {route === 'SafeBoot' && <SafeBootScreen />}
        {route === 'Calibration' && <CalibrationScreen />}
        {route === 'Keyboard' && <KeyboardScreen />}
        {route === 'GazeTest' && <GazeTestScreen />}
        <StatusBar style="auto" />
      </GazeProvider>
    </GlobalErrorBoundary>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', justifyContent: 'space-around', paddingTop: 40, paddingBottom: 8, backgroundColor: '#0b1220' },
  hBtn: { paddingHorizontal: 10, paddingVertical: 6, backgroundColor: '#111827', borderRadius: 8 },
  hTxt: { color: '#e5e7eb', fontWeight: '700' },
});


