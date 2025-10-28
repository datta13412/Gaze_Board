import React from 'react';
import { View, Text, ScrollView, StyleSheet } from 'react-native';

type Props = React.PropsWithChildren<{}>;
type State = { error: any; info: any };

export default class GlobalErrorBoundary extends React.Component<Props, State> {
  state: State = { error: null, info: null };

  static getDerivedStateFromError(error: any) {
    return { error };
  }

  componentDidCatch(error: any, info: any) {
    // eslint-disable-next-line no-console
    console.error('[GlobalErrorBoundary]', error, info);
    this.setState({ info });
  }

  render() {
    const { error, info } = this.state;
    if (!error) return this.props.children as any;
    const details = {
      message: String(error?.message || error),
      stack: String(error?.stack || ''),
      componentStack: info?.componentStack || '',
    };
    return (
      <View style={styles.container}>
        <Text style={styles.title}>App Error</Text>
        <ScrollView style={styles.box} contentContainerStyle={{ padding: 12 }}>
          <Text selectable style={styles.text}>{JSON.stringify(details, null, 2)}</Text>
        </ScrollView>
        <Text style={styles.tip}>Restart Metro with: expo start --tunnel -c</Text>
      </View>
    );
  }
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#111827', paddingTop: 60, paddingHorizontal: 12 },
  title: { color: '#fca5a5', fontSize: 20, fontWeight: '700', marginBottom: 12 },
  box: { flex: 1, backgroundColor: '#0b1220', borderRadius: 8 },
  text: { color: '#e5e7eb', fontFamily: 'Courier' },
  tip: { marginTop: 8, color: '#9ca3af' },
});





