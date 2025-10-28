# React Native Integration with GazeTrack Backend

## ✅ **Backend Compatibility Analysis**

### **What Works Out of the Box:**
- ✅ **HTTP Endpoints**: All REST endpoints work perfectly
- ✅ **GPT-2 Next Word Prediction**: Fully compatible
- ✅ **Calibration Storage**: Works with HTTP POST requests
- ✅ **Health Check**: Standard HTTP GET request

### **What Needs Modification:**
- ⚠️ **WebSocket Gaze Tracking**: Requires React Native WebSocket implementation
- ⚠️ **Camera Access**: React Native has different camera APIs
- ⚠️ **Real-time Frame Processing**: Different approach needed

## 🔧 **Required Modifications**

### **1. WebSocket Implementation**

#### **Backend Changes (Optional)**
```python
# backend/app/main.py - Add CORS for React Native
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for your React Native app
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

#### **React Native WebSocket Client**
```javascript
// GazeWebSocketProvider.js
import { useState, useEffect } from 'react';

const useGazeWebSocket = () => {
  const [gazeData, setGazeData] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('connecting');
  const [ws, setWs] = useState(null);

  useEffect(() => {
    const websocket = new WebSocket('ws://YOUR_BACKEND_IP:8007/ws/gaze');
    
    websocket.onopen = () => {
      setConnectionStatus('connected');
      setWs(websocket);
    };
    
    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setGazeData(data);
    };
    
    websocket.onclose = () => {
      setConnectionStatus('disconnected');
    };
    
    websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
      setConnectionStatus('error');
    };
    
    return () => {
      websocket.close();
    };
  }, []);

  const sendFrame = (frameData) => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: 'frame',
        data: frameData,
        timestamp: new Date().toISOString()
      }));
    }
  };

  return { gazeData, connectionStatus, sendFrame };
};
```

### **2. Camera Integration**

#### **React Native Camera Setup**
```bash
# Install required packages
npm install react-native-vision-camera
npm install react-native-image-base64
```

#### **Camera Component**
```javascript
// CameraComponent.js
import { Camera, useCameraDevices } from 'react-native-vision-camera';
import { useState, useEffect } from 'react';

const CameraComponent = ({ onFrameCapture }) => {
  const devices = useCameraDevices();
  const device = devices.back;
  const [hasPermission, setHasPermission] = useState(false);

  useEffect(() => {
    const requestPermission = async () => {
      const permission = await Camera.requestCameraPermission();
      setHasPermission(permission === 'authorized');
    };
    requestPermission();
  }, []);

  const captureFrame = async () => {
    if (cameraRef.current) {
      const photo = await cameraRef.current.takePhoto({
        qualityPrioritization: 'speed',
        skipMetadata: true,
      });
      
      // Convert to base64
      const base64 = await convertToBase64(photo.path);
      onFrameCapture(base64);
    }
  };

  if (!hasPermission) return <Text>No camera permission</Text>;
  if (!device) return <Text>No camera device</Text>;

  return (
    <Camera
      ref={cameraRef}
      style={StyleSheet.absoluteFill}
      device={device}
      isActive={true}
      photo={true}
    />
  );
};
```

### **3. HTTP API Integration**

#### **API Service**
```javascript
// apiService.js
const API_BASE_URL = 'http://YOUR_BACKEND_IP:8007';

export const apiService = {
  // Health check
  async checkHealth() {
    const response = await fetch(`${API_BASE_URL}/health`);
    return response.json();
  },

  // Next word prediction
  async getNextWordSuggestions(context, k = 3) {
    const response = await fetch(`${API_BASE_URL}/lm/suggest`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ context, k }),
    });
    return response.json();
  },

  // Calibration
  async storeCalibration(calibrationData) {
    const response = await fetch(`${API_BASE_URL}/calibration`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(calibrationData),
    });
    return response.json();
  },
};
```

## 📱 **React Native App Structure**

### **Main App Component**
```javascript
// App.js
import React, { useState } from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { GazeProvider } from './contexts/GazeContext';

const Stack = createStackNavigator();

export default function App() {
  return (
    <GazeProvider>
      <NavigationContainer>
        <Stack.Navigator>
          <Stack.Screen name="Calibration" component={CalibrationScreen} />
          <Stack.Screen name="Keyboard" component={KeyboardScreen} />
          <Stack.Screen name="Phrases" component={PhraseScreen} />
        </Stack.Navigator>
      </NavigationContainer>
    </GazeProvider>
  );
}
```

### **Gaze Context Provider**
```javascript
// contexts/GazeContext.js
import React, { createContext, useContext } from 'react';
import { useGazeWebSocket } from '../hooks/useGazeWebSocket';

const GazeContext = createContext();

export const GazeProvider = ({ children }) => {
  const gazeData = useGazeWebSocket();

  return (
    <GazeContext.Provider value={gazeData}>
      {children}
    </GazeContext.Provider>
  );
};

export const useGaze = () => {
  const context = useContext(GazeContext);
  if (!context) {
    throw new Error('useGaze must be used within a GazeProvider');
  }
  return context;
};
```

## 🎯 **Screen Implementations**

### **Calibration Screen**
```javascript
// screens/CalibrationScreen.js
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { CameraComponent } from '../components/CameraComponent';
import { useGaze } from '../contexts/GazeContext';

const CalibrationScreen = ({ navigation }) => {
  const { gazeData, sendFrame } = useGaze();
  const [calibrationStep, setCalibrationStep] = useState(0);
  const [timeRemaining, setTimeRemaining] = useState(30);

  const calibrationPoints = [
    { position: 'center', label: 'Look at center' },
    { position: 'top-left', label: 'Look at top-left' },
    { position: 'top-right', label: 'Look at top-right' },
    { position: 'bottom-left', label: 'Look at bottom-left' },
    { position: 'bottom-right', label: 'Look at bottom-right' },
  ];

  useEffect(() => {
    if (timeRemaining > 0) {
      const timer = setTimeout(() => setTimeRemaining(timeRemaining - 1), 1000);
      return () => clearTimeout(timer);
    } else {
      navigation.navigate('Keyboard');
    }
  }, [timeRemaining]);

  return (
    <View style={styles.container}>
      <CameraComponent onFrameCapture={sendFrame} />
      <View style={styles.overlay}>
        <Text style={styles.title}>Eye Calibration</Text>
        <Text style={styles.timeRemaining}>Time: {timeRemaining}s</Text>
        <View style={styles.calibrationDot} />
        <Text style={styles.instructions}>
          {calibrationPoints[calibrationStep].label}
        </Text>
        <View style={styles.gazeIndicator} />
      </View>
    </View>
  );
};
```

### **Keyboard Screen**
```javascript
// screens/KeyboardScreen.js
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { useGaze } from '../contexts/GazeContext';

const KeyboardScreen = ({ navigation }) => {
  const { gazeData } = useGaze();
  const [selectedKey, setSelectedKey] = useState(null);
  const [gazeHoldTime, setGazeHoldTime] = useState(0);
  const [currentInput, setCurrentInput] = useState('');

  const keyboardLayout = [
    ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
    ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L'],
    ['Z', 'X', 'C', 'V', 'B', 'N', 'M'],
    ['SPACE', 'BACKSPACE', 'ENTER']
  ];

  useEffect(() => {
    if (gazeData && !gazeData.blink) {
      const hoveredKey = getHoveredKey(gazeData.x, gazeData.y);
      
      if (hoveredKey === selectedKey) {
        setGazeHoldTime(prev => prev + 100);
      } else {
        setSelectedKey(hoveredKey);
        setGazeHoldTime(0);
      }

      if (gazeHoldTime >= 1500) { // 1.5 seconds
        handleKeyPress(selectedKey);
        setGazeHoldTime(0);
        setSelectedKey(null);
      }
    } else {
      setGazeHoldTime(0);
      setSelectedKey(null);
    }
  }, [gazeData, gazeHoldTime, selectedKey]);

  return (
    <View style={styles.container}>
      <Text style={styles.inputDisplay}>{currentInput}</Text>
      <View style={styles.keyboard}>
        {keyboardLayout.map((row, rowIndex) => (
          <View key={rowIndex} style={styles.keyboardRow}>
            {row.map((key, keyIndex) => (
              <TouchableOpacity
                key={keyIndex}
                style={[
                  styles.key,
                  selectedKey === `${rowIndex}-${keyIndex}` && styles.selectedKey
                ]}
              >
                <Text style={styles.keyText}>{key}</Text>
              </TouchableOpacity>
            ))}
          </View>
        ))}
      </View>
    </View>
  );
};
```

## 🔧 **Configuration Requirements**

### **Network Configuration**
```javascript
// config.js
export const CONFIG = {
  BACKEND_URL: 'http://YOUR_BACKEND_IP:8007',
  WEBSOCKET_URL: 'ws://YOUR_BACKEND_IP:8007/ws/gaze',
  CAMERA_PERMISSIONS: ['camera'],
  GAZE_THRESHOLDS: {
    KEY_SELECTION: 1500, // 1.5 seconds
    PHRASE_SELECTION: 2000, // 2 seconds
  }
};
```

### **Package.json Dependencies**
```json
{
  "dependencies": {
    "react": "^18.0.0",
    "react-native": "^0.72.0",
    "react-native-vision-camera": "^3.0.0",
    "react-native-image-base64": "^0.2.0",
    "@react-navigation/native": "^6.0.0",
    "@react-navigation/stack": "^6.0.0"
  }
}
```

## ⚠️ **Important Considerations**

### **1. Network Configuration**
- **Backend IP**: Replace `YOUR_BACKEND_IP` with actual IP address
- **CORS**: Configure backend CORS for React Native
- **Firewall**: Ensure ports 8007 are accessible

### **2. Performance**
- **Frame Rate**: Limit camera frame rate to prevent overload
- **Image Quality**: Use lower quality for faster processing
- **Battery**: Camera usage drains battery quickly

### **3. Platform Differences**
- **iOS**: Requires camera permissions in Info.plist
- **Android**: Requires camera permissions in AndroidManifest.xml
- **WebSocket**: May need different implementation for older React Native versions

## 🚀 **Deployment Steps**

1. **Backend Setup**: Ensure backend is running and accessible
2. **React Native Setup**: Install dependencies and configure camera
3. **Network Configuration**: Set correct IP addresses
4. **Testing**: Test WebSocket connection and camera access
5. **Optimization**: Adjust frame rates and quality for performance

Your backend is fully compatible with React Native! The main changes are in the frontend implementation to handle camera access and WebSocket connections in the React Native environment.



