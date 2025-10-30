import React from 'react';
import { Platform, View, TouchableOpacity, Text, StyleSheet } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import CalibrationScreen from './src/screens/CalibrationScreen';
import KeyboardScreen from './src/screens/KeyboardScreen';
import GlobalErrorBoundary from './src/components/GlobalErrorBoundary';
import { GazeProvider, useGazeContext } from './src/context/GazeContext';

type RouteKey = 'Calibration' | 'Keyboard';

export default function App() {
  const [route, setRoute] = React.useState<RouteKey>('Calibration');
  
  return (
    <GlobalErrorBoundary>
      <GazeProvider navigateToKeyboard={() => setRoute('Keyboard')}>
        <InnerShell route={route} setRoute={setRoute} />
        <StatusBar style="light" />
      </GazeProvider>
    </GlobalErrorBoundary>
  );
}

const InnerShell: React.FC<{ route: RouteKey; setRoute: (r: RouteKey) => void }> = ({ route, setRoute }) => {
  const NavBtn: React.FC<{label: string; onPress: () => void; active: boolean}> = ({ label, onPress, active }) => (
    <TouchableOpacity accessibilityLabel={label} onPress={onPress} style={[styles.navBtn, active && styles.navBtnActive]}>
      <Text style={[styles.navTxt, active && styles.navTxtActive]}>{label}</Text>
    </TouchableOpacity>
  );
  return (
    <View style={{ flex: 1, backgroundColor: '#0a0f1a' }}>
      <View style={styles.header}>
        <View style={styles.navPill}>
          <NavBtn label="Calibration" onPress={() => setRoute('Calibration')} active={route==='Calibration'} />
          <NavBtn label="Keyboard" onPress={() => setRoute('Keyboard')} active={route==='Keyboard'} />
        </View>
      </View>
      {route === 'Calibration' && <CalibrationScreen />}
      {route === 'Keyboard' && <KeyboardScreen />}
    </View>
  );
};

const styles = StyleSheet.create({
  header: { paddingTop: 48, paddingHorizontal: 20, paddingBottom: 12, backgroundColor: '#fafafa', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', borderBottomWidth: 1, borderBottomColor: '#e0e0e0' },
  navPill: { flexDirection: 'row', flexWrap: 'wrap', flex: 1, backgroundColor: '#f5f5f5', borderRadius: 12, padding: 3 },
  navBtn: { paddingHorizontal: 14, paddingVertical: 9, borderRadius: 9 },
  navBtnActive: { backgroundColor: '#ffffff', shadowColor: '#000', shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.08, shadowRadius: 2, elevation: 2 },
  navTxt: { color: '#6b7280', fontFamily: Platform.OS === 'ios' ? 'System' : 'sans-serif', fontWeight: '500', fontSize: 14, letterSpacing: -0.2 },
  navTxtActive: { color: '#1f2937', fontWeight: '600' },
  demoBtn: { paddingVertical: 9, paddingHorizontal: 14, backgroundColor: '#3b82f6', borderRadius: 9, marginLeft: 10, shadowColor: '#3b82f6', shadowOffset: { width: 0, height: 2 }, shadowOpacity: 0.25, shadowRadius: 3, elevation: 3 },
  demoBtnOn: { backgroundColor: '#10b981' },
  demoTxt: { color: '#ffffff', fontFamily: Platform.OS === 'ios' ? 'System' : 'sans-serif', fontWeight: '600', fontSize: 14 },
});


