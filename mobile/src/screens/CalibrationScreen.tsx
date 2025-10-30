import React, { useCallback, useEffect, useRef, useState } from 'react';
import { View, Text, StyleSheet, Dimensions, TouchableOpacity } from 'react-native';
import * as FileSystem from 'expo-file-system';
import { Audio } from 'expo-av';
import { CameraView, useCameraPermissions } from 'expo-camera';
// No navigation context in debug; treat screen as always focused
import { useGazeContext } from '../context/GazeContext';
import { useGazeWebSocket } from '../hooks/useGazeWebSocket';

const { width, height } = Dimensions.get('window');

// New calibration: Center, Up, Down, Left, Right
const DIR_POINTS = [
  { x: 0.5, y: 0.5, label: 'Center' },
  { x: 0.5, y: 0.2, label: 'Up' },
  { x: 0.5, y: 0.8, label: 'Down' },
  { x: 0.2, y: 0.5, label: 'Left' },
  { x: 0.8, y: 0.5, label: 'Right' },
];

export default function CalibrationScreen() {
  const isFocused = true;
  // Support both new and older Expo Go: prefer static hook if present, otherwise the exported hook
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraView | null>(null);
  const { connected, sendFrame } = useGazeWebSocket();
  const [step, setStep] = useState(0);
  const [msLeft, setMsLeft] = useState(3000);
  const { gaze, setCalibration, backendUrl } = useGazeContext();
  const samplesRef = useRef<{x:number,y:number}[]>([]);
  const collectedRef = useRef<{label:string, avgX:number, avgY:number}[]>([]);

  useEffect(() => { if (!permission?.granted) requestPermission(); }, [permission]);

  // Auto-advance each target after 3000ms and collect samples in one loop
  useEffect(() => {
    if (step >= DIR_POINTS.length) return;
    setMsLeft(3000);
    samplesRef.current = [];
    let active = true;
    const id = setInterval(() => {
      if (!active) return;
      setMsLeft((v) => {
        const nv = v - 50;
        if (nv <= 0) {
          // finalize this step
          const arr = samplesRef.current.splice(0);
          if (arr.length > 0) {
            const avgX = arr.reduce((s, p) => s + p.x, 0) / arr.length;
            const avgY = arr.reduce((s, p) => s + p.y, 0) / arr.length;
            collectedRef.current.push({ label: DIR_POINTS[step].label, avgX, avgY });
          } else {
            // push a placeholder using last known or center
            collectedRef.current.push({ label: DIR_POINTS[step].label, avgX: gaze?.x ?? 0.5, avgY: gaze?.y ?? 0.5 });
          }
          // audio cue
          playDing(backendUrl);
          // advance
          setStep((s) => s + 1);
          return 3000;
        }
        return nv;
      });
    }, 50);
    return () => { active = false; clearInterval(id); };
  }, [step]);

  // When finished, compute thresholds, store calibration, and auto-navigate to keyboard
  const { navigateToKeyboard } = useGazeContext();
  useEffect(() => {
    if (step >= DIR_POINTS.length && collectedRef.current.length === DIR_POINTS.length) {
      const center = collectedRef.current.find(p => p.label === 'Center')!;
      const up = collectedRef.current.find(p => p.label === 'Up')!;
      const down = collectedRef.current.find(p => p.label === 'Down')!;
      const left = collectedRef.current.find(p => p.label === 'Left')!;
      const right = collectedRef.current.find(p => p.label === 'Right')!;

      // Derive enter/exit thresholds from midpoints between center and directional samples
      const thX = Math.max(Math.abs(right.avgX - center.avgX), Math.abs(center.avgX - left.avgX)) * 0.6;
      const thY = Math.max(Math.abs(down.avgY - center.avgY), Math.abs(center.avgY - up.avgY)) * 0.6;

      setCalibration({
        center: { x: center.avgX, y: center.avgY },
        enter: { x: thX, y: thY },
        exit: { x: thX * 0.5, y: thY * 0.5 },
        speedPxPerSec: Math.min(width, height) * 0.7,
      });
      // Keep user informed
      // eslint-disable-next-line no-console
      console.log('[CALIB] complete', { center: { x: center.avgX, y: center.avgY }, thX, thY });
      
      // Auto-navigate to keyboard after 1 second
      setTimeout(() => {
        console.log('[CALIB] Auto-navigating to Keyboard screen');
        navigateToKeyboard();
      }, 1000);
    }
  }, [step, navigateToKeyboard]);

  // Stream frames at ~10-12 fps during calibration
  useEffect(() => {
    let active = true;
    let timer: any;
    const loop = async () => {
      if (!active) return;
      try {
        if (cameraRef.current && isFocused) {
          const photo = await cameraRef.current.takePictureAsync({
            quality: 0.4,
            base64: true,
            skipProcessing: true,
          });
          if (photo?.base64) sendFrame(photo.base64);
        }
      } catch {}
      timer = setTimeout(loop, 80); // ~12.5 fps
    };
    loop();
    return () => { active = false; clearTimeout(timer); };
  }, [isFocused]);

  // Collect samples for current target when tracking (called by loop)
  useEffect(() => {
    if (step >= DIR_POINTS.length) return;
    if (!gaze || gaze.tracking === false) return;
    samplesRef.current.push({ x: gaze.x, y: gaze.y });
  }, [gaze?.x, gaze?.y, step]);

  // No separate finalize effect (handled in timer)

  if (!permission?.granted) {
    return <View style={styles.center}><Text>Requesting camera permission…</Text></View>;
  }

  const p = DIR_POINTS[Math.min(step, DIR_POINTS.length - 1)];

  return (
    <View style={styles.container}>
      {isFocused && (
        <CameraView ref={cameraRef} style={styles.camera} facing="front" />
      )}
      <View style={styles.overlay} pointerEvents="none">
        <Text style={styles.title}>Calibration</Text>
        <Text style={styles.subtitle}>Look at the dot: {p.label} ({Math.max(0, msLeft)} ms)</Text>
        <View style={[styles.dot, { left: p.x * width - 10, top: p.y * height - 10 }]} />
        <Text style={styles.help}>Tip: keep head steady, only move your eyes.</Text>
      </View>
      <View style={styles.controls} pointerEvents="auto">
        {step < DIR_POINTS.length ? (
          <TouchableOpacity style={styles.btn} onPress={() => setStep((s) => Math.min(DIR_POINTS.length, s + 1))}><Text style={styles.btnTxt}>Skip</Text></TouchableOpacity>
        ) : (
          <Text style={styles.doneTxt}>✓ Complete! Redirecting...</Text>
        )}
      </View>
    </View>
  );
}

// Play a short "ding" using backend TTS (keeps package size small)
async function playDing(backendUrl: string) {
  try {
    const res = await fetch(`${backendUrl}/tts`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: 'ding' }) });
    if (!res.ok) return;
    const buf = await res.arrayBuffer();
    const bytes = new Uint8Array(buf);
    // base64 encode
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=';
    let out = '';
    for (let i = 0; i < bytes.length; i += 3) {
      const b1 = bytes[i], b2 = bytes[i+1] ?? 0, b3 = bytes[i+2] ?? 0;
      const triplet = (b1 << 16) | (b2 << 8) | b3;
      out += alphabet[(triplet >> 18) & 0x3f] + alphabet[(triplet >> 12) & 0x3f] + (i + 1 < bytes.length ? alphabet[(triplet >> 6) & 0x3f] : '=') + (i + 2 < bytes.length ? alphabet[triplet & 0x3f] : '=');
    }
    const fileUri = FileSystem.cacheDirectory + `ding-${Date.now()}.mp3`;
    await FileSystem.writeAsStringAsync(fileUri, out, { encoding: FileSystem.EncodingType.Base64 });
    const sound = new Audio.Sound();
    await sound.loadAsync({ uri: fileUri });
    await sound.playAsync();
  } catch {}
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000' },
  camera: { flex: 1 },
  overlay: { position: 'absolute', left: 0, right: 0, top: 0, bottom: 0 },
  title: { marginTop: 40, textAlign: 'center', color: '#fff', fontSize: 20, fontWeight: '600' },
  subtitle: { marginTop: 6, textAlign: 'center', color: '#ddd', fontSize: 14 },
  dot: { position: 'absolute', width: 20, height: 20, borderRadius: 10, backgroundColor: '#22c55e' },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  help: { position: 'absolute', bottom: 16, left: 0, right: 0, textAlign: 'center', color: '#9ca3af' },
  controls: { position: 'absolute', right: 12, bottom: 12 },
  btn: { backgroundColor: '#111827', paddingHorizontal: 12, paddingVertical: 8, borderRadius: 8 },
  btnTxt: { color: '#e5e7eb', fontWeight: '700' },
  doneTxt: { color: '#10b981', fontWeight: '700' },
});


