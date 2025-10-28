import { useEffect, useRef, useState } from 'react';
import { useGazeContext } from '../context/GazeContext';

export function useGazeWebSocket() {
  const { wsUrl, setGaze } = useGazeContext();
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<number>(0);
  const pingTimerRef = useRef<any>(null);
  const [connected, setConnected] = useState(false);
  const [messageCount, setMessageCount] = useState(0);
  const [gazeMessageCount, setGazeMessageCount] = useState(0);
  const printedOnceRef = useRef(false);

  useEffect(() => {
    // Verbose WS lifecycle logs for debugging connectivity issues
    // eslint-disable-next-line no-console
    console.log('[WS] init', wsUrl);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      // eslint-disable-next-line no-console
      console.log('[WS] open');
      setConnected(true);
      reconnectRef.current = 0; // reset backoff
      try { ws.send(JSON.stringify({ type: 'ping', ts: Date.now() })); } catch {}
      // Keepalive ping every 15s
      try { if (pingTimerRef.current) clearInterval(pingTimerRef.current); } catch {}
      pingTimerRef.current = setInterval(() => {
        try {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'ping', ts: Date.now() }));
          }
        } catch {}
      }, 15000);
    };
    ws.onclose = (ev) => {
      setConnected(false);
      // eslint-disable-next-line no-console
      console.warn('[WS] close', { code: (ev as any)?.code, reason: (ev as any)?.reason });
      try { if (pingTimerRef.current) clearInterval(pingTimerRef.current); } catch {}
      // Exponential backoff reconnect
      const backoff = Math.min(10000, 1000 * Math.pow(2, reconnectRef.current));
      reconnectRef.current += 1;
      setTimeout(() => {
        // trigger effect by updating wsUrl dependency equivalently: open a new socket
        // eslint-disable-next-line no-console
        console.log('[WS] reconnecting after', backoff, 'ms');
        const w = new WebSocket(wsUrl);
        wsRef.current = w;
        // Reassign handlers (duplicate logic kept simple)
        w.onopen = ws.onopen as any;
        w.onmessage = ws.onmessage as any;
        w.onerror = ws.onerror as any;
        w.onclose = ws.onclose as any;
      }, backoff);
    };
    ws.onerror = (err) => {
      setConnected(false);
      // eslint-disable-next-line no-console
      console.error('[WS] error', err);
    };
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        // eslint-disable-next-line no-console
        console.log('[WS] message', msg?.type);
        if (msg?.type === 'gaze' && msg?.data && !printedOnceRef.current) {
          printedOnceRef.current = true;
          // eslint-disable-next-line no-console
          console.log('[GAZE]', msg.data);
        }
        setMessageCount((v) => v + 1);
        if (msg?.type === 'gaze' && msg?.data) {
          setGazeMessageCount((v) => v + 1);
          const d = msg.data;
          const x = Number(d.x);
          const y = Number(d.y);
          const fps = d?.fps != null ? Number(d.fps) : undefined;
          const procMs = d?.proc_ms != null ? Number(d.proc_ms) : undefined;
          if (Number.isFinite(x) && Number.isFinite(y)) {
            // Surface backend debug fields to the app for diagnostics
            const ndx0 = (typeof d.ndx0 === 'number') ? d.ndx0 : undefined;
            const ndy0 = (typeof d.ndy0 === 'number') ? d.ndy0 : undefined;
            const bias_dx = (typeof d.bias_dx === 'number') ? d.bias_dx : undefined;
            const bias_dy = (typeof d.bias_dy === 'number') ? d.bias_dy : undefined;
            const ear = (typeof d.ear === 'number') ? d.ear : undefined;
            setGaze({ x, y, blink: !!d.blink, tracking: d.tracking, fps, procMs, dir: d.dir, ndx0, ndy0, bias_dx, bias_dy, ear } as any);
          }
        }
        if (msg?.type === 'error') {
          // eslint-disable-next-line no-console
          console.warn('[WS] server error', msg?.message);
        }
      } catch {}
    };

    return () => {
      try { ws.close(); } catch {}
    };
  }, [wsUrl]);

  // Convert base64 string (no data URL prefix) to raw bytes
  const b64ToBytes = (b64: string): Uint8Array => {
    try {
      const bin = atob(b64);
      const len = bin.length;
      const bytes = new Uint8Array(len);
      for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
      return bytes;
    } catch {
      return new Uint8Array();
    }
  };

  const sendFrame = (base64Jpeg: string) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      try {
        const bytes = b64ToBytes(base64Jpeg);
        if (bytes.length > 0 && (ws as any).send) {
          // Prefer binary frames for lower overhead
          (ws as any).send(bytes);
          return;
        }
      } catch {}
      // Fallback to JSON if binary send fails
      ws.send(JSON.stringify({ type: 'frame', data: base64Jpeg, timestamp: Date.now() }));
    }
  };

  return { connected, sendFrame, messageCount, gazeMessageCount };
}




