// Polyfills required by React Navigation
import 'react-native-gesture-handler';
// Disable native screens to avoid iOS sheet detent issues passing 'large' into numeric props
import { enableScreens } from 'react-native-screens';
enableScreens(false);

import { registerRootComponent } from 'expo';
import App from './App';
import { logRuntimeEnv } from './src/utils/env';

// --- Deep style validator to catch invalid string -> number props (e.g., "large") ---
import React from 'react';
const NUMERIC_STYLE_KEYS = new Set([
  'width','height','top','left','right','bottom','minWidth','minHeight','maxWidth','maxHeight',
  'margin','marginTop','marginRight','marginBottom','marginLeft','marginHorizontal','marginVertical',
  'padding','paddingTop','paddingRight','paddingBottom','paddingLeft','paddingHorizontal','paddingVertical',
  'borderWidth','borderTopWidth','borderRightWidth','borderBottomWidth','borderLeftWidth','borderRadius',
  'borderTopLeftRadius','borderTopRightRadius','borderBottomLeftRadius','borderBottomRightRadius',
  'fontSize','lineHeight','letterSpacing','opacity','elevation','zIndex','gap','rowGap','columnGap'
]);
function isPercentString(v){ return typeof v==='string' && /%$/.test(v); }
function validateStyle(style, owner){
  if (!style) return;
  const styles = Array.isArray(style) ? style : [style];
  for (const s of styles){
    if (!s || typeof s !== 'object') continue;
    for (const [k,v] of Object.entries(s)){
      if (NUMERIC_STYLE_KEYS.has(k) && typeof v === 'string' && !isPercentString(v)){
        // eslint-disable-next-line no-console
        console.error(`[StyleTypeError] ${owner||'component'} style.${k} expects number, got string: "${v}"`);
      }
    }
  }
}
const _createElement = React.createElement;
React.createElement = function(type, props, ...children){
  try{ if (props && props.style) validateStyle(props.style, typeof type==='string'?type:type?.name); }catch{ /*noop*/ }
  return _createElement(type, props, ...children);
};

logRuntimeEnv();
registerRootComponent(App);


