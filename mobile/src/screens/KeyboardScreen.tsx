import React, { useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, StyleSheet, useWindowDimensions, TouchableOpacity } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
// No navigation container in debug; assume focused
import { useGazeContext } from '../context/GazeContext';
import { useGazeWebSocket } from '../hooks/useGazeWebSocket';
import * as FileSystem from 'expo-file-system';
import { Audio } from 'expo-av';


// Aligned grid: 3 rows x 10 columns for consistent up/down neighbors
// Last row includes ENTER and SPACE duplicated to fill columns
const KEY_GRID: string[][] = [
  ['Q','W','E','R','T','Y','U','I','O','P'],
  ['A','S','D','F','G','H','J','K','L','BACK'],
  ['Z','X','C','V','B','N','M','ENTER','SPACE','SPACE'],
];

// Precompute positions for quick lookup
const GRID_ROWS = KEY_GRID.length;
const GRID_COLS = KEY_GRID[0].length;
const KEY_POS = new Map<string, {row:number,col:number}>();
KEY_GRID.forEach((row, r) => row.forEach((k, c) => KEY_POS.set(k, { row: r, col: c })));

export default function KeyboardScreen() {
  const { width, height } = useWindowDimensions();
  const isFocused = true;
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraView | null>(null);
  const { gaze, wsUrl, backendUrl, calibration } = useGazeContext();
  const { connected, sendFrame, messageCount, gazeMessageCount } = useGazeWebSocket();

  const [text, setText] = useState('');
  const [hoverKey, setHoverKey] = useState<string | null>(null);
  const [dwellMs, setDwellMs] = useState(0); // dwell time on current key
  const DWELL_TARGET_MS = 5000; // 5s dwell to select
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [hoverSugIdx, setHoverSugIdx] = useState<number | null>(null);
  const [sugHoldMs, setSugHoldMs] = useState(0);
  const [health, setHealth] = useState<'ok' | 'down' | 'checking'>('checking');
  const [framesSent, setFramesSent] = useState(0);
  const [gazeRecv, setGazeRecv] = useState(0);
  const [dot, setDot] = useState<{x:number,y:number}|null>(null);
  const [cursor, setCursor] = useState<{x:number,y:number}>({ x: width / 2, y: height / 2 });
  const dirRef = useRef<{dx:number,dy:number}>({ dx: 0, dy: 0 });
  // Adaptive center and smoothing for direction detection
  const emaRef = useRef<{x:number,y:number}>({ x: 0.5, y: 0.5 });
  const centerRef = useRef<{x:number,y:number,ready:boolean,count:number}>({ x: 0.5, y: 0.5, ready: false, count: 0 });
  const lastDirRef = useRef<{dx:number,dy:number}>({ dx: 0, dy: 0 });
  // Discrete grid navigation state
  const [gridRow, setGridRow] = useState(1); // start on middle row
  const [gridCol, setGridCol] = useState(4); // near center
  const [debug, setDebug] = useState(false);
  const prevDirRef = useRef<{dx:number,dy:number}>({ dx: 0, dy: 0 });
  const stableMsRef = useRef<number>(0);
  const lastStepTsRef = useRef<number>(0);

  // Request permission once on mount if not granted
  useEffect(() => {
    if (!permission?.granted && permission?.canAskAgain !== false) {
      requestPermission();
    }
  }, [permission]);

  // Backend health indicator (device → backend) with debug logs
  useEffect(() => {
    let mounted = true;
    const tick = async () => {
      try {
        setHealth('checking');
        // eslint-disable-next-line no-console
        console.log('[HEALTH] probing', `${backendUrl}/health`);
        const r = await fetch(`${backendUrl}/health`);
        if (mounted) setHealth(r.ok ? 'ok' : 'down');
        // eslint-disable-next-line no-console
        console.log('[HEALTH] result', r.ok ? 'ok' : 'down', r.status);
      } catch (e) {
        if (mounted) setHealth('down');
        // eslint-disable-next-line no-console
        console.warn('[HEALTH] error', (e as any)?.message);
      }
    };
    tick();
    const id = setInterval(tick, 5000);
    return () => { mounted = false; clearInterval(id); };
  }, [backendUrl]);

  // Stream frames with in-flight guard (aim 8-12 fps depending on device)
  useEffect(() => {
    let active = true;
    let timer: any;
    let inFlight = false;
    const loop = async () => {
      if (!active) return;
      try {
        if (cameraRef.current && isFocused && permission?.granted && connected && !inFlight) {
          inFlight = true;
          const photo = await cameraRef.current.takePictureAsync({ quality: 0.10, base64: true, skipProcessing: true, enableShutterSound: false } as any);
          if (photo?.base64) {
            sendFrame(photo.base64);
            setFramesSent((v) => v + 1);
          }
          inFlight = false;
        }
      } catch {}
      timer = setTimeout(loop, 70);
    };
    loop();
    return () => { active = false; clearTimeout(timer); };
  }, [isFocused, permission?.granted, connected]);

  // Map current grid position to key and manage dwell selection
  const layoutMetrics = useMemo(() => {
    const rowHeights = [0.25, 0.25, 0.25, 0.25];
    const rowTop: number[] = [];
    let acc = 0.18; // reserve ~18% for status/suggestions
    for (const h of rowHeights) { rowTop.push(acc); acc += h; }
    return { rowHeights, rowTop };
  }, []);

  useEffect(() => {
    if (!gaze || gaze.tracking === false) {
      setHoverKey(null); setHoverSugIdx(null); setSugHoldMs(0); setDwellMs(0); return;
    }
    const row = KEY_GRID[gridRow];
    const key = row[Math.min(row.length - 1, Math.max(0, gridCol))];
    // If key changed, reset dwell
    setHoverKey((prev) => {
      if (prev !== key) setDwellMs(0);
      return key;
    });

    // Update red dot to key center
    const { rowHeights, rowTop } = layoutMetrics;
    const gy = (rowTop[gridRow] + rowHeights[gridRow] / 2) * height;
    const cols = GRID_COLS;
    const gx = ((gridCol + 0.5) / cols) * width;
    setCursor({ x: gx, y: gy });
  }, [gaze, gridRow, gridCol]);

  // Count received gaze samples
  useEffect(() => {
    if (!gaze) return;
    setGazeRecv((v) => v + 1);
    setDot({ x: Math.max(0, Math.min(1, gaze.x)), y: Math.max(0, Math.min(1, gaze.y)) });
    const dir = gaze.dir || 'CENTER';
    let dx = 0, dy = 0;
    if (dir === 'LEFT') dx = -1; else if (dir === 'RIGHT') dx = 1;
    if (dir === 'UP') dy = -1; else if (dir === 'DOWN') dy = 1;
    dirRef.current = { dx, dy };
    // Discrete stepping timing
    const now = Date.now();
    const same = dx === prevDirRef.current.dx && dy === prevDirRef.current.dy;
    if (same) stableMsRef.current += 50; else stableMsRef.current = 0;
    prevDirRef.current = { dx, dy };
    const enterHoldMs = calibration?.moveHoldMs ?? 110;
    const repeatEveryMs = calibration?.repeatMs ?? 150;
    if (dx !== 0 || dy !== 0) {
      // moving: reset dwell timer
      setDwellMs(0);
      if (stableMsRef.current >= enterHoldMs && now - lastStepTsRef.current >= repeatEveryMs) {
        if (dy === -1) setGridRow((r) => Math.max(0, r - 1));
        if (dy === 1) setGridRow((r) => Math.min(GRID_ROWS - 1, r + 1));
        if (dx === -1) setGridCol((c) => Math.max(0, c - 1));
        if (dx === 1) setGridCol((c) => Math.min(GRID_COLS - 1, c + 1));
        lastStepTsRef.current = now;
      }
    }
    // When centered (no movement), accumulate dwell and select at 5s
    if (dx === 0 && dy === 0 && hoverKey) {
      setDwellMs((v) => {
        const nv = v + 50;
        if (nv >= DWELL_TARGET_MS) {
          commitKey(hoverKey);
          return 0;
        }
        return nv;
      });
    }
  }, [gaze?.x, gaze?.y, gaze?.dir]);

  // Blink-to-press: rising edge triggers commitKey
  const prevBlinkRef = useRef<boolean>(false);
  const lastPressRef = useRef<number>(0);
  useEffect(() => {
    if (!gaze) return;
    const blink = !!gaze.blink;
    const now = Date.now();
    const debounceMs = 280;
    const row = KEY_GRID[gridRow];
    const key = row[Math.min(row.length - 1, Math.max(0, gridCol))];
    if (blink && !prevBlinkRef.current && now - lastPressRef.current >= debounceMs) {
      commitKey(key);
      lastPressRef.current = now;
    }
    prevBlinkRef.current = blink;
  }, [gaze?.blink, gridRow, gridCol]);

  // Animate cursor by direction; constant speed
  useEffect(() => {
    let mounted = true;
    let last = Date.now();
    const speed = calibration?.speedPxPerSec ?? Math.min(width, height) * 0.6; // px/sec
    const step = () => {
      if (!mounted) return;
      const now = Date.now();
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const { dx, dy } = dirRef.current;
      if (dx !== 0 || dy !== 0) {
        setCursor((p) => {
          const nx = Math.max(6, Math.min(width - 6, p.x + dx * speed * dt));
          const ny = Math.max(6, Math.min(height - 6, p.y + dy * speed * dt));
          return { x: nx, y: ny };
        });
      }
      requestAnimationFrame(step as any);
    };
    const id = requestAnimationFrame(step as any);
    return () => { mounted = false; cancelAnimationFrame(id as any); };
  }, []);

  const commitKey = (k: string) => {
    if (k === 'SPACE') {
      setText((t) => t + ' ');
      fetchSuggestions();
      return;
    }
    if (k === 'BACK') { setText((t) => t.slice(0, -1)); return; }
    if (k === 'ENTER') { triggerTTS(text.trim()); return; }
    setText((t) => t + k);
  };

  const fetchSuggestions = async () => {
    try {
      const res = await fetch(`${backendUrl}/lm/suggest`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ context: text, k: 3 })
      });
      const data = await res.json();
      setSuggestions(data.suggestions || []);
    } catch {}
  };

  const selectSuggestion = (idx: number) => {
    const s = suggestions[idx];
    if (!s) return;
    setText((t) => `${t}${s} `);
    setSuggestions([]);
  };

  // quick base64 encoder for Uint8Array
  const base64FromBytes = (bytes: Uint8Array) => {
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=';
    let out = '';
    let i = 0;
    for (; i < bytes.length; i += 3) {
      const [b1, b2 = 0, b3 = 0] = [bytes[i], bytes[i+1], bytes[i+2]];
      const triplet = (b1 << 16) | (b2 << 8) | b3;
      out += alphabet[(triplet >> 18) & 0x3f] + alphabet[(triplet >> 12) & 0x3f] +
             (i + 1 < bytes.length ? alphabet[(triplet >> 6) & 0x3f] : '=') +
             (i + 2 < bytes.length ? alphabet[triplet & 0x3f] : '=');
    }
    return out;
  };

  const triggerTTS = async (phrase: string) => {
    if (!phrase) return;
    try {
      const res = await fetch(`${backendUrl}/tts`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: phrase })
      });
      if (!res.ok) return;
      const buf = await res.arrayBuffer();
      const bytes = new Uint8Array(buf);
      const base64 = base64FromBytes(bytes);
      const fileUri = FileSystem.cacheDirectory + `tts-${Date.now()}.mp3`;
      await FileSystem.writeAsStringAsync(fileUri, base64, { encoding: FileSystem.EncodingType.Base64 });
      const sound = new Audio.Sound();
      await sound.loadAsync({ uri: fileUri });
      await sound.playAsync();
    } catch {}
  };

  // Permission gate UI
  if (!permission?.granted) {
    return (
      <View style={styles.container}>
        <View style={styles.permBox}>
          <Text style={styles.permTitle}>Camera permission required</Text>
          <Text style={styles.permText}>Enable the camera to use gaze for keyboard selection.</Text>
          <TouchableOpacity style={styles.permBtn} onPress={() => requestPermission()}>
            <Text style={styles.permBtnTxt}>Enable Camera</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {isFocused && permission?.granted && (
        <CameraView
          ref={cameraRef}
          style={styles.miniCam}
          facing="front"
        />
      )}
      <View style={styles.overlay}>
        <View style={styles.statusRow}>
          <Text style={styles.statusTxt}>WS: {connected ? 'connected' : 'disconnected'}</Text>
          <Text style={styles.statusTxt}>Backend: {health}</Text>
          <Text style={styles.statusTxt}>Gaze: {gaze ? `${gaze.x.toFixed(2)}, ${gaze.y.toFixed(2)}` : 'none'}</Text>
        </View>
        <View style={styles.statusRow}>
          <Text style={styles.statusTxt}>DIR: {gaze?.dir ?? 'CENTER'}</Text>
          <Text style={styles.statusTxt}>BLINK: {gaze?.blink ? 'yes' : 'no'}</Text>
          <Text style={styles.statusTxt}>KEY: ({gridRow},{gridCol}) {KEY_GRID[gridRow][gridCol]}</Text>
          <Text style={styles.statusTxt}>FPS: {gaze?.fps ? gaze.fps.toFixed(1) : '0.0'}</Text>
        </View>
        <View style={styles.statusRow}>
          <Text style={styles.statusTxt}>WS: {messageCount}</Text>
          <Text style={styles.statusTxt}>Gaze: {gazeMessageCount}</Text>
          <Text style={styles.statusTxt}>Frames: {framesSent}</Text>
        </View>
        <Text style={styles.text}>{text}</Text>
        <View style={styles.suggestions}>
          {suggestions.map((s, i) => (
            <View key={i} style={[styles.suggestion, hoverSugIdx === i && styles.suggestionHover]}>
              <Text style={styles.suggestionText}>{s}</Text>
              {hoverSugIdx === i && (
                <View style={[styles.progress, { width: (Math.min(1, sugHoldMs / 1500) * 100 + '%') as any }]} />
              )}
            </View>
          ))}
        </View>

        <View style={[styles.dot, { left: cursor.x - 6, top: cursor.y - 6 }]} />
        <View style={styles.keyboard}>
          {KEY_GRID.map((row, rIdx) => (
            <View key={rIdx} style={styles.row}>
              {row.map((k, c) => {
                const isActive = hoverKey === k && rIdx === gridRow && c === gridCol;
                const progress = isActive ? Math.min(1, dwellMs / DWELL_TARGET_MS) : 0;
                return (
                  <View key={`${k}-${rIdx}-${c}`} style={[styles.key, isActive && styles.keyHover]}>
                    <Text style={styles.keyText}>{k}</Text>
                    {isActive && (
                      <View style={[styles.progressBarWrap]}>
                        <View style={[styles.progressBar, { width: `${progress*100}%` }]} />
                      </View>
                    )}
                  </View>
                );
              })}
            </View>
          ))}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000' },
  camera: { position: 'absolute', left: 0, right: 0, top: 0, bottom: 0, opacity: 0 },
  miniCam: {
    position: 'absolute',
    right: 10,
    bottom: 10,
    width: 140,
    height: 180,
    borderRadius: 8,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: '#374151',
  },
  overlay: { position: 'absolute', left: 0, right: 0, top: 0, bottom: 0 },
  dot: { position: 'absolute', width: 12, height: 12, borderRadius: 6, backgroundColor: '#ef4444', opacity: 0.8 },
  permBox: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 24 },
  permTitle: { color: '#fff', fontSize: 20, fontWeight: '700', marginBottom: 8 },
  permText: { color: '#9ca3af', textAlign: 'center', marginBottom: 16 },
  permBtn: { backgroundColor: '#10b981', paddingHorizontal: 16, paddingVertical: 10, borderRadius: 8 },
  permBtnTxt: { color: '#0b1220', fontWeight: '700' },
  statusRow: { marginTop: 12, paddingHorizontal: 12, flexDirection: 'row', justifyContent: 'space-between' },
  statusTxt: { color: '#9ca3af', fontSize: 12 },
  text: { color: '#fff', fontSize: 22, textAlign: 'center', marginTop: 4 },
  suggestions: { flexDirection: 'row', justifyContent: 'space-evenly', alignItems: 'center', height: '14%' as any },
  suggestion: { backgroundColor: '#111827', paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8 },
  suggestionHover: { backgroundColor: '#10b981' },
  progress: { position: 'absolute', left: 0, bottom: 0, height: 3, backgroundColor: '#34d399', borderBottomLeftRadius: 8, borderBottomRightRadius: 8 },
  suggestionText: { color: '#e5e7eb' },
  keyboard: { position: 'absolute', left: 8, right: 8, top: '18%' as any, bottom: 10, justifyContent: 'space-evenly' },
  row: { flexDirection: 'row', justifyContent: 'space-evenly', marginVertical: 4 },
  key: { flex: 1, marginHorizontal: 4, paddingVertical: 24, borderRadius: 10, backgroundColor: '#1f2937', alignItems: 'center', justifyContent: 'center' },
  keyHover: { backgroundColor: '#10b981' },
  keyText: { color: '#fff', fontSize: 24, fontWeight: '700' },
  progressBarWrap: { position: 'absolute', left: 0, right: 0, bottom: 0, height: 6, backgroundColor: '#0f172a', borderBottomLeftRadius: 10, borderBottomRightRadius: 10 },
  progressBar: { position: 'absolute', left: 0, top: 0, bottom: 0, backgroundColor: '#34d399', borderBottomLeftRadius: 10, borderBottomRightRadius: 10 },
});


