import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import * as FileSystem from 'expo-file-system';

export type GazeData = {
  x: number;
  y: number;
  blink?: boolean;
  tracking?: boolean;
  fps?: number;
  procMs?: number;
  dir?: 'LEFT' | 'RIGHT' | 'UP' | 'DOWN' | 'CENTER';
  // Debug fields surfaced from backend to help diagnose tracking
  ndx0?: number;
  ndy0?: number;
  bias_dx?: number;
  bias_dy?: number;
  ear?: number;
};

export type CalibrationConfig = {
  center: { x: number; y: number };
  enter: { x: number; y: number }; // hysteresis enter thresholds along x/y
  exit: { x: number; y: number };  // hysteresis exit thresholds along x/y
  speedPxPerSec: number;
  moveHoldMs?: number;
  repeatMs?: number;
};

type GazeContextValue = {
  gaze: GazeData | null;
  setGaze: (g: GazeData | null) => void;
  backendUrl: string;
  wsUrl: string;
  calibration: CalibrationConfig | null;
  setCalibration: (c: CalibrationConfig | null) => void;
  navigateToKeyboard: () => void;
};

const GazeContext = createContext<GazeContextValue | null>(null);

export const GazeProvider: React.FC<React.PropsWithChildren<{ navigateToKeyboard?: () => void }>> = ({ children, navigateToKeyboard }) => {
  const [gaze, setGaze] = useState<GazeData | null>(null);
  const [calibration, setCalibration] = useState<CalibrationConfig | null>(null);
  const calibPath = FileSystem.documentDirectory + 'gazetrack-calibration.json';

  // TODO: replace with your LAN IP
  const backendHost = 'https://believe-integer-smilies-utc.trycloudflare.com';
  const base = backendHost.replace(/\/+$/, '');
  const wsHost = base.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:') + '/ws/gaze';

  // Load calibration on mount
  useEffect(() => {
    (async () => {
      try {
        const info = await FileSystem.getInfoAsync(calibPath);
        if (info.exists) {
          const raw = await FileSystem.readAsStringAsync(calibPath);
          const parsed = JSON.parse(raw);
          setCalibration(parsed);
        }
      } catch {}
    })();
  }, []);

  // Persist calibration whenever it changes
  useEffect(() => {
    (async () => {
      try {
        if (calibration) {
          await FileSystem.writeAsStringAsync(calibPath, JSON.stringify(calibration));
        }
      } catch {}
    })();
  }, [calibration]);

  const value = useMemo(() => ({
    gaze,
    setGaze,
    backendUrl: backendHost,
    wsUrl: wsHost,
    calibration,
    setCalibration,
    navigateToKeyboard: navigateToKeyboard || (() => {}),
  }), [gaze, calibration, navigateToKeyboard]);

  return (
    <GazeContext.Provider value={value}>
      {children}
    </GazeContext.Provider>
  );
};

export const useGazeContext = () => {
  const ctx = useContext(GazeContext);
  if (!ctx) throw new Error('useGazeContext must be used within GazeProvider');
  return ctx;
};


