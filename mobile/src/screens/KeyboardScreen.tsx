import React, { useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, StyleSheet, useWindowDimensions, TouchableOpacity, Platform } from 'react-native';
// No navigation container in debug; assume focused
import { useGazeContext } from '../context/GazeContext';
import { useGazeWebSocket } from '../hooks/useGazeWebSocket';
import * as FileSystem from 'expo-file-system';
import { Audio } from 'expo-av';
import * as Speech from 'expo-speech';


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

// Map special keys to symbols
const getKeyDisplay = (key: string): string => {
  switch(key) {
    case 'ENTER': return '↵'; // Return/Enter symbol
    case 'BACK': return '⌫'; // Backspace symbol
    case 'SPACE': return '⎵'; // Space symbol
    default: return key;
  }
};

export default function KeyboardScreen() {
  const { width, height } = useWindowDimensions();
  const isFocused = true;
  const { gaze, wsUrl, backendUrl, calibration } = useGazeContext();
  const { connected, sendFrame, messageCount, gazeMessageCount } = useGazeWebSocket();

  const [text, setText] = useState('');
  const [hoverKey, setHoverKey] = useState<string | null>(null);
  const [dwellMs, setDwellMs] = useState(0); // dwell time on current key
  const DWELL_TARGET_MS = 5000; // 5 seconds to select a key
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [hoverSugIdx, setHoverSugIdx] = useState<number | null>(null);
  const [sugHoldMs, setSugHoldMs] = useState(0);
  const [health, setHealth] = useState<'ok' | 'down' | 'checking'>('checking');
  const [framesSent, setFramesSent] = useState(0);
  const [gazeRecv, setGazeRecv] = useState(0);
  const [ttsActive, setTtsActive] = useState(false);
  
  // No floating cursor in UI; highlight current key instead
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
  // No camera permission needed on Keyboard screen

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

  // No frame streaming from Keyboard screen; use GazeTest for live streaming


  // Demo progression is driven by mock DIR stream from context; no teleporting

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
    
    // Check if we're in the keyboard grid range
    if (gridRow >= 0 && gridRow < KEY_GRID.length) {
      const row = KEY_GRID[gridRow];
      const key = row[Math.min(row.length - 1, Math.max(0, gridCol))];
      // If key changed, reset dwell
      setHoverKey((prev) => {
        if (prev !== key) setDwellMs(0);
        return key;
      });
    } else {
      // We're outside keyboard grid (e.g., in suggestions area)
      setHoverKey(null);
    }

    // Update red dot to key center
    // Red dot removed; highlight-only UX
  }, [gaze, gridRow, gridCol]);

  // Edge-detected directional stepping with debounce (DISABLED IN DEMO)
  const prevDirStrRef = useRef<string>('CENTER');
  const lastDirChangeRef = useRef<number>(0);
  
  useEffect(() => {
    if (!gaze) return;
    setGazeRecv((v) => v + 1);
    
    const dir = gaze.dir || 'CENTER';
    const now = Date.now();
    
    // Edge detection: step on direction change
    const dirChanged = dir !== prevDirStrRef.current;
    const MIN_STEP_INTERVAL = 180; // ms between steps to prevent spam
    
    if (dirChanged) {
      lastDirChangeRef.current = now;
      prevDirStrRef.current = dir;
    }
    
    // Step logic: move one key when dir changes and enough time has passed
    if (dir !== 'CENTER' && (now - lastStepTsRef.current) >= MIN_STEP_INTERVAL) {
      if (dirChanged || (now - lastDirChangeRef.current) >= 400) {
        // Step once per direction change, or repeat if held
        if (dir === 'UP') setGridRow((r) => Math.max(0, r - 1));
        else if (dir === 'DOWN') setGridRow((r) => Math.min(GRID_ROWS - 1, r + 1));
        else if (dir === 'LEFT') setGridCol((c) => Math.max(0, c - 1));
        else if (dir === 'RIGHT') setGridCol((c) => Math.min(GRID_COLS - 1, c + 1));
        
        lastStepTsRef.current = now;
        setDwellMs(0); // Reset dwell when moving
      }
    }
    
    // Reset dwell when not centered
    if (dir !== 'CENTER') {
      setDwellMs(0);
    }
  }, [gaze?.dir]);

  // Continuous dwell accumulation when centered
  useEffect(() => {
    if (!gaze || gaze.dir !== 'CENTER' || !hoverKey) return;
    
    const timer = setInterval(() => {
      setDwellMs((v) => {
        const nv = v + 50;
        if (nv >= DWELL_TARGET_MS) {
          commitKey(hoverKey);
          return 0;
        }
        return nv;
      });
    }, 50);
    
    return () => clearInterval(timer);
  }, [gaze?.dir, hoverKey, DWELL_TARGET_MS]);

  // Blink-to-press: rising edge triggers commitKey
  const prevBlinkRef = useRef<boolean>(false);
  const lastPressRef = useRef<number>(0);
  useEffect(() => {
    if (!gaze) return;
    const blink = !!gaze.blink;
    const now = Date.now();
    const debounceMs = 280;
    
    // Only process blink if we're in valid keyboard range
    if (gridRow >= 0 && gridRow < KEY_GRID.length) {
      const row = KEY_GRID[gridRow];
      const key = row[Math.min(row.length - 1, Math.max(0, gridCol))];
      if (blink && !prevBlinkRef.current && now - lastPressRef.current >= debounceMs) {
        commitKey(key);
        lastPressRef.current = now;
      }
    }
    prevBlinkRef.current = blink;
  }, [gaze?.blink, gridRow, gridCol]);

  // No free cursor animation in keyboard demo

  const commitKey = (k: string) => {
    console.log(`[COMMIT] Key: ${k}, Current text: "${text}"`);
    
    if (k === 'SPACE') {
      setText((prevText) => {
        const newText = prevText + ' ';
        console.log(`[SPACE] New text: "${newText}"`);
        // Trigger suggestions after state update
        setTimeout(() => {
          {
            fetchSuggestions();
          }
        }, 150);
        return newText;
      });
      return;
    }
    
    if (k === 'BACK') {
      setText((t) => t.slice(0, -1));
      setSuggestions([]);
      return;
    }
    
    if (k === 'ENTER') {
      console.log(`[ENTER] Triggering TTS for: "${text}"`);
      if (text.trim()) {
        setTtsActive(true);
        console.log('[TTS] Active set to TRUE');
        
        // Use expo-speech for instant, native TTS
        Speech.speak(text.trim(), {
          language: 'en-US',
          pitch: 1.0,
          rate: 0.9,
          onDone: () => {
            console.log('[TTS] Speech completed');
            setTtsActive(false);
          },
          onError: (err) => {
            console.error('[TTS] Speech error:', err);
            setTtsActive(false);
          },
        });
        
        console.log('[TTS] Speech initiated');
      }
      return;
    }
    
    // Regular letter
    setText((t) => {
      const newText = t + k;
      console.log(`[LETTER] Added ${k}, new text: "${newText}"`);
      return newText;
    });
  };

  const fetchSuggestions = async () => {
    console.log(`[FETCH_SUGGESTIONS] Current text: "${text}"`);
    
    try {
      const res = await fetch(`${backendUrl}/lm/suggest`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ context: text, k: 3 })
      });
      const data = await res.json();
      setSuggestions(data.suggestions || []);
    } catch (e) {
      console.error('[SUGGESTIONS] Error:', e);
    }
  };

  const selectSuggestion = (idx: number) => {
    const s = suggestions[idx];
    if (!s) return;
    setText((t) => `${t}${s.toUpperCase()} `); // Always uppercase suggestions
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

  // No permission gate on keyboard screen

  return (
    <View style={styles.container}>
      {/* Camera preview removed on keyboard screen */}
      <View style={styles.overlay}>
        {/* TTS INDICATOR - ALWAYS VISIBLE WHEN ACTIVE */}
        {ttsActive && (
          <View style={styles.ttsIndicatorBanner}>
            <Text style={styles.ttsBannerText}>🔊 Speaking: "{text}"</Text>
          </View>
        )}
        
        <View style={styles.textDisplay}>
          <Text style={styles.textOutput}>{text || ' '}</Text>
        </View>
        
        {/* SUGGESTIONS - APPLE STYLE */}
        {suggestions.length > 0 && (
          <View style={styles.suggestionsBar}>
            {suggestions.map((s, i) => {
              const isSugActive = hoverSugIdx === i;
              const sugProgress = isSugActive ? Math.min(1, dwellMs / DWELL_TARGET_MS) : 0;
              const sugTimeRemaining = isSugActive && sugProgress > 0 ? Math.max(0, Math.ceil((DWELL_TARGET_MS - dwellMs) / 100) / 10) : 0;
              return (
                <TouchableOpacity key={i} style={[styles.suggestionChip, isSugActive && styles.suggestionChipActive]} activeOpacity={0.7}>
                  <Text style={[styles.suggestionChipText, isSugActive && styles.suggestionChipTextActive]}>{s}</Text>
                  {isSugActive && sugProgress > 0 && (
                    <>
                      <Text style={styles.suggestionTimerText}>{sugTimeRemaining.toFixed(1)}s</Text>
                      <View style={[styles.suggestionProgressBarWrap]}>
                        <View style={[styles.suggestionProgressBar, { width: `${sugProgress*100}%` }]} />
                      </View>
                    </>
                  )}
                </TouchableOpacity>
              );
            })}
          </View>
        )}

        {/* Red dot removed; highlight-only */}
        <View style={styles.keyboard}>
          {KEY_GRID.map((row, rIdx) => (
            <View key={rIdx} style={styles.row}>
              {row.map((k, c) => {
                const isActive = hoverKey === k && rIdx === gridRow && c === gridCol;
                const progress = isActive ? Math.min(1, dwellMs / DWELL_TARGET_MS) : 0;
                const timeRemaining = isActive && progress > 0 ? Math.max(0, Math.ceil((DWELL_TARGET_MS - dwellMs) / 100) / 10) : 0;
                return (
                  <View key={`${k}-${rIdx}-${c}`} style={[styles.key, isActive && styles.keyHover]}>
                    <Text style={[styles.keyText, isActive && styles.keyTextActive]}>{getKeyDisplay(k)}</Text>
                    {isActive && progress > 0 && (
                      <>
                        <Text style={styles.timerText}>{timeRemaining.toFixed(1)}s</Text>
                        <View style={[styles.progressBarWrap]}>
                          <View style={[styles.progressBar, { width: `${progress*100}%` }]} />
                        </View>
                      </>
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
  container: { flex: 1, backgroundColor: '#f8f9fa' },
  overlay: { flex: 1 },
  debugBar: { paddingHorizontal: 16, paddingVertical: 8, backgroundColor: '#fef3c7', borderBottomWidth: 1, borderBottomColor: '#fcd34d' },
  debugText: { fontSize: 12, fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace', color: '#92400e', fontWeight: '500' },
  textDisplay: { paddingHorizontal: 24, paddingVertical: 20, backgroundColor: '#ffffff', borderBottomWidth: 1, borderBottomColor: '#e5e7eb', minHeight: 90, justifyContent: 'center' },
  textOutput: { fontSize: 26, fontFamily: Platform.OS === 'ios' ? 'System' : 'sans-serif', fontWeight: '400', color: '#1f2937', lineHeight: 34, letterSpacing: -0.3 },
  ttsIndicator: { marginTop: 12, paddingHorizontal: 14, paddingVertical: 8, backgroundColor: '#10b981', borderRadius: 20, alignSelf: 'flex-start' },
  ttsText: { fontSize: 14, fontFamily: Platform.OS === 'ios' ? 'System' : 'sans-serif', fontWeight: '600', color: '#ffffff', letterSpacing: -0.2 },
  suggestionsBar: { 
    flexDirection: 'row', 
    paddingHorizontal: 16, 
    paddingVertical: 12, 
    backgroundColor: '#f9fafb', 
    gap: 10, 
    borderBottomWidth: 2, 
    borderBottomColor: '#3b82f6',
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  suggestionChip: { 
    paddingHorizontal: 18, 
    paddingVertical: 10, 
    backgroundColor: '#ffffff', 
    borderRadius: 20, 
    borderWidth: 1.5, 
    borderColor: '#3b82f6',
    shadowColor: '#3b82f6',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.2,
    shadowRadius: 3,
    elevation: 2,
    position: 'relative',
  },
  suggestionChipActive: {
    backgroundColor: '#3b82f6',
    borderColor: '#3b82f6',
    transform: [{ scale: 1.05 }],
  },
  suggestionChipText: { 
    fontSize: 16, 
    fontFamily: Platform.OS === 'ios' ? 'System' : 'sans-serif', 
    fontWeight: '600', 
    color: '#3b82f6', 
    letterSpacing: -0.3 
  },
  suggestionChipTextActive: {
    color: '#ffffff',
  },
  suggestionTimerText: {
    position: 'absolute',
    top: 2,
    right: 4,
    fontSize: 10,
    fontFamily: Platform.OS === 'ios' ? 'System' : 'monospace',
    fontWeight: '700',
    color: '#ffffff',
    backgroundColor: '#10b981',
    paddingHorizontal: 4,
    paddingVertical: 1,
    borderRadius: 3,
  },
  suggestionProgressBarWrap: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    height: 4,
    backgroundColor: 'rgba(255,255,255,0.3)',
    borderBottomLeftRadius: 20,
    borderBottomRightRadius: 20,
    overflow: 'hidden',
  },
  suggestionProgressBar: {
    height: '100%',
    backgroundColor: '#10b981',
  },
  keyboard: { flex: 1, paddingHorizontal: 6, paddingTop: 12, paddingBottom: 8, justifyContent: 'space-evenly' },
  row: { flexDirection: 'row', justifyContent: 'space-evenly', marginVertical: 3 },
  key: { flex: 1, marginHorizontal: 3, paddingVertical: 20, borderRadius: 8, backgroundColor: '#ffffff', alignItems: 'center', justifyContent: 'center', shadowColor: '#000', shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.1, shadowRadius: 2, elevation: 2, borderWidth: 1, borderColor: '#e5e7eb' },
  keyHover: { backgroundColor: '#3b82f6', borderColor: '#3b82f6', transform: [{ scale: 1.02 }] },
  keyText: { fontSize: 20, fontFamily: Platform.OS === 'ios' ? 'System' : 'sans-serif', fontWeight: '600', color: '#1f2937', letterSpacing: -0.3 },
  keyTextActive: { color: '#ffffff' },
  timerText: { 
    position: 'absolute', 
    top: 4, 
    right: 6, 
    fontSize: 12, 
    fontFamily: Platform.OS === 'ios' ? 'System' : 'monospace', 
    fontWeight: '700', 
    color: '#ffffff', 
    backgroundColor: '#10b981', 
    paddingHorizontal: 6, 
    paddingVertical: 2, 
    borderRadius: 4,
    overflow: 'hidden',
  },
  progressBarWrap: { position: 'absolute', left: 0, right: 0, bottom: 0, height: 8, backgroundColor: '#e5e7eb', borderBottomLeftRadius: 8, borderBottomRightRadius: 8, overflow: 'hidden' },
  progressBar: { height: '100%', backgroundColor: '#10b981' },
  
  // TTS BANNER - PROMINENT AND VISIBLE
  ttsIndicatorBanner: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    backgroundColor: '#10b981',
    paddingVertical: 16,
    paddingHorizontal: 20,
    zIndex: 9999,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 10,
  },
  ttsBannerText: {
    fontSize: 20,
    fontWeight: '700',
    color: '#ffffff',
    textAlign: 'center',
    ...(Platform.OS === 'ios' && { fontFamily: 'System' }),
  },
  
  // SUGGESTIONS LABEL
  suggestionsLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#6b7280',
    marginRight: 8,
    ...(Platform.OS === 'ios' && { fontFamily: 'System' }),
  },
});


