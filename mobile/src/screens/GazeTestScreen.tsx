import React, { useEffect, useRef, useState } from 'react';
import { View, Text, StyleSheet, Image, TouchableOpacity } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { useGazeContext } from '../context/GazeContext';
import { useGazeWebSocket } from '../hooks/useGazeWebSocket';

export default function GazeTestScreen() {
  const { backendUrl, gaze } = useGazeContext();
  const { connected, sendFrame } = useGazeWebSocket();
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraView | null>(null);
  const [imgUri, setImgUri] = useState<string>('');
  const [running, setRunning] = useState<boolean>(true);
  const timerRef = useRef<any>(null);

  useEffect(() => {
    if (!running) return;
    const tick = () => {
      const ts = Date.now();
      setImgUri(`${backendUrl.replace(/\/+$/, '')}/debug/last_frame_annotated?ts=${ts}`);
    };
    tick();
    timerRef.current = setInterval(tick, 500);
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, [backendUrl, running]);

  // Stream frames to backend while on test screen
  useEffect(() => {
    if (!permission?.granted) requestPermission();
  }, [permission]);

  useEffect(() => {
    let active = true; let timer: any; let inFlight = false;
    const loop = async () => {
      if (!active) return;
      try {
        if (cameraRef.current && permission?.granted && connected && running && !inFlight) {
          inFlight = true;
          const photo = await cameraRef.current.takePictureAsync({ quality: 0.10, base64: true, skipProcessing: true, enableShutterSound: false } as any);
          if (photo?.base64) sendFrame(photo.base64);
          inFlight = false;
        }
      } catch {}
      timer = setTimeout(loop, 70);
    };
    loop();
    return () => { active = false; clearTimeout(timer); };
  }, [permission?.granted, connected, running]);

  return (
    <View style={styles.container}>
      {permission?.granted && (
        <CameraView ref={cameraRef} style={styles.hiddenCam} facing="front" />
      )}
      <View style={styles.hud}>
        <Text style={styles.hudTxt}>DIR: {gaze?.dir ?? '-'}</Text>
        <Text style={styles.hudTxt}>BLINK: {gaze?.blink ? 'yes' : 'no'}</Text>
        <Text style={styles.hudTxt}>ndx0: {(gaze as any)?.ndx0 ?? '-'}</Text>
        <Text style={styles.hudTxt}>ndy0: {(gaze as any)?.ndy0 ?? '-'}</Text>
        <Text style={styles.hudTxt}>bias: ({(gaze as any)?.bias_dx ?? '-'}, {(gaze as any)?.bias_dy ?? '-'})</Text>
        <Text style={styles.hudTxt}>EAR: {(gaze as any)?.ear ?? '-'}</Text>
        <Text style={styles.hudTxt}>FPS: {gaze?.fps ?? '-'}</Text>
      </View>

      <View style={styles.imageWrap}>
        {!!imgUri && (
          <Image source={{ uri: imgUri }} style={styles.image} resizeMode="contain" />
        )}
      </View>

      <View style={styles.controls}>
        <TouchableOpacity style={styles.btn} onPress={() => setRunning(true)}>
          <Text style={styles.btnTxt}>Start</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.btnSecondary} onPress={() => setRunning(false)}>
          <Text style={styles.btnSecondaryTxt}>Stop</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0b1220' },
  hiddenCam: { position: 'absolute', width: 1, height: 1, opacity: 0 },
  hud: { flexDirection: 'row', flexWrap: 'wrap', paddingHorizontal: 12, paddingTop: 12, gap: 12 },
  hudTxt: { color: '#9ca3af', fontSize: 12 },
  imageWrap: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 8 },
  image: { width: '100%', height: '100%' },
  controls: { flexDirection: 'row', justifyContent: 'center', gap: 12, paddingBottom: 16 },
  btn: { backgroundColor: '#10b981', paddingHorizontal: 16, paddingVertical: 10, borderRadius: 8 },
  btnTxt: { color: '#0b1220', fontWeight: '700' },
  btnSecondary: { backgroundColor: '#111827', paddingHorizontal: 16, paddingVertical: 10, borderRadius: 8, borderWidth: 1, borderColor: '#374151' },
  btnSecondaryTxt: { color: '#e5e7eb', fontWeight: '700' },
});


