import { Platform } from 'react-native';
import Constants from 'expo-constants';

export function logRuntimeEnv() {
  try {
    const expoVersion = Constants.expoVersion ?? (Constants.manifest2 as any)?.sdkVersion ?? 'unknown';
    const appOwnership = (Constants.appOwnership as any) ?? 'unknown';
    // @ts-ignore Hermes global
    const isHermes = !!global.HermesInternal;
    // Fabric / Turbo detection (best-effort)
    // @ts-ignore
    const isTurbo = !!global.__turboModuleProxy;
    console.log('[ENV]', {
      platform: Platform.OS,
      appOwnership,
      expoVersion,
      reactNativeVersion: (global as any)?.__fbBatchedBridgeConfig?.remoteModuleConfig ? 'legacy' : 'modern',
      isHermes,
      isTurbo,
    });
  } catch (e) {
    console.log('[ENV] failed to log runtime env', e);
  }
}





