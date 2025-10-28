# GazeTrack Frontend Architecture

## 🎯 **App Overview**
A gaze-controlled interface for disabled students to interact with digital keyboards and phrase prediction using eye tracking technology.

## 🏗️ **Core Components**

### **1. Main App Container (`App.jsx`)**
```jsx
// Main application state management
const App = () => {
  const [appState, setAppState] = useState('calibration'); // calibration | keyboard | phrases
  const [gazeData, setGazeData] = useState(null);
  const [selectedKey, setSelectedKey] = useState(null);
  const [predictedPhrases, setPredictedPhrases] = useState([]);
  
  return (
    <div className="app">
      <GazeWebSocketProvider>
        {appState === 'calibration' && <CalibrationScreen />}
        {appState === 'keyboard' && <KeyboardScreen />}
        {appState === 'phrases' && <PhrasePredictionScreen />}
      </GazeWebSocketProvider>
    </div>
  );
};
```

### **2. Gaze WebSocket Provider (`GazeWebSocketProvider.jsx`)**
```jsx
// Real-time gaze data connection
const GazeWebSocketProvider = ({ children }) => {
  const [gazeData, setGazeData] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('connecting');
  
  useEffect(() => {
    const ws = new WebSocket('ws://127.0.0.1:8007/ws/gaze');
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setGazeData(data);
    };
    
    return () => ws.close();
  }, []);
  
  return (
    <GazeContext.Provider value={{ gazeData, connectionStatus }}>
      {children}
    </GazeContext.Provider>
  );
};
```

## 🎮 **Screen Components**

### **3. Calibration Screen (`CalibrationScreen.jsx`)**
```jsx
const CalibrationScreen = () => {
  const { gazeData } = useGazeContext();
  const [calibrationStep, setCalibrationStep] = useState(0);
  const [calibrationPoints, setCalibrationPoints] = useState([]);
  const [timeRemaining, setTimeRemaining] = useState(30); // 30 seconds total
  
  const calibrationSequence = [
    { position: 'center', label: 'Look at the center dot', duration: 6 },
    { position: 'top-left', label: 'Look at top-left corner', duration: 6 },
    { position: 'top-right', label: 'Look at top-right corner', duration: 6 },
    { position: 'bottom-left', label: 'Look at bottom-left corner', duration: 6 },
    { position: 'bottom-right', label: 'Look at bottom-right corner', duration: 6 }
  ];
  
  // Auto-advance calibration after time limit
  useEffect(() => {
    if (timeRemaining > 0) {
      const timer = setTimeout(() => setTimeRemaining(timeRemaining - 1), 1000);
      return () => clearTimeout(timer);
    } else {
      // Calibration complete, move to keyboard
      setAppState('keyboard');
    }
  }, [timeRemaining]);
  
  return (
    <div className="calibration-screen">
      <div className="calibration-header">
        <h2>Eye Calibration</h2>
        <div className="time-remaining">Time: {timeRemaining}s</div>
      </div>
      
      <div className="calibration-dot" style={getCalibrationDotPosition()}>
        <div className="dot"></div>
      </div>
      
      <div className="calibration-instructions">
        <h3>{calibrationSequence[calibrationStep].label}</h3>
        <div className="progress-bar">
          <div className="progress" style={{width: `${(calibrationStep / calibrationSequence.length) * 100}%`}}></div>
        </div>
      </div>
      
      <div className="gaze-feedback">
        <div className="gaze-indicator" style={{left: gazeData?.x * 100 + '%', top: gazeData?.y * 100 + '%'}}></div>
        <div className="blink-status">Blink: {gazeData?.blink ? 'Detected' : 'No'}</div>
      </div>
    </div>
  );
};
```

### **4. Keyboard Screen (`KeyboardScreen.jsx`)**
```jsx
const KeyboardScreen = () => {
  const { gazeData } = useGazeContext();
  const [selectedKey, setSelectedKey] = useState(null);
  const [gazeHoldTime, setGazeHoldTime] = useState(0);
  const [gazeThreshold] = useState(1500); // 1.5 seconds to select key
  const [keyboardLayout, setKeyboardLayout] = useState('qwerty');
  
  // Key selection logic with gaze hold timing
  useEffect(() => {
    if (gazeData && !gazeData.blink) {
      const hoveredKey = getHoveredKey(gazeData.x, gazeData.y);
      
      if (hoveredKey === selectedKey) {
        setGazeHoldTime(prev => prev + 100); // Update every 100ms
      } else {
        setSelectedKey(hoveredKey);
        setGazeHoldTime(0);
      }
      
      // Auto-select key after hold threshold
      if (gazeHoldTime >= gazeThreshold) {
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
    <div className="keyboard-screen">
      <div className="keyboard-header">
        <h2>Gaze Keyboard</h2>
        <div className="input-display">{currentInput}</div>
        <div className="gaze-status">
          Position: ({gazeData?.x?.toFixed(2)}, {gazeData?.y?.toFixed(2)})
          {gazeData?.blink && <span className="blink-warning">Blink detected!</span>}
        </div>
      </div>
      
      <div className="keyboard-grid">
        {KEYBOARD_LAYOUTS[keyboardLayout].map((row, rowIndex) => (
          <div key={rowIndex} className="keyboard-row">
            {row.map((key, keyIndex) => (
              <div
                key={keyIndex}
                className={`key ${selectedKey === `${rowIndex}-${keyIndex}` ? 'selected' : ''}`}
                style={{
                  backgroundColor: selectedKey === `${rowIndex}-${keyIndex}` 
                    ? `rgba(0, 255, 0, ${Math.min(gazeHoldTime / gazeThreshold, 1)})`
                    : 'white'
                }}
              >
                <span className="key-text">{key}</span>
                {selectedKey === `${rowIndex}-${keyIndex}` && (
                  <div className="hold-progress">
                    <div 
                      className="progress-bar" 
                      style={{width: `${(gazeHoldTime / gazeThreshold) * 100}%`}}
                    ></div>
                  </div>
                )}
              </div>
            ))}
          </div>
        ))}
      </div>
      
      <div className="keyboard-controls">
        <button onClick={() => setAppState('phrases')}>Phrase Prediction</button>
        <button onClick={() => setAppState('calibration')}>Recalibrate</button>
      </div>
    </div>
  );
};
```

### **5. Phrase Prediction Screen (`PhrasePredictionScreen.jsx`)**
```jsx
const PhrasePredictionScreen = () => {
  const { gazeData } = useGazeContext();
  const [predictedPhrases, setPredictedPhrases] = useState([]);
  const [selectedPhrase, setSelectedPhrase] = useState(null);
  const [gazeHoldTime, setGazeHoldTime] = useState(0);
  const [phraseThreshold] = useState(2000); // 2 seconds to select phrase
  const [currentContext, setCurrentContext] = useState('');
  
  // Fetch predicted phrases based on current context
  useEffect(() => {
    if (currentContext.length > 0) {
      fetchPredictedPhrases(currentContext);
    }
  }, [currentContext]);
  
  // Phrase selection with gaze hold timing
  useEffect(() => {
    if (gazeData && !gazeData.blink) {
      const hoveredPhrase = getHoveredPhrase(gazeData.x, gazeData.y);
      
      if (hoveredPhrase === selectedPhrase) {
        setGazeHoldTime(prev => prev + 100);
      } else {
        setSelectedPhrase(hoveredPhrase);
        setGazeHoldTime(0);
      }
      
      // Auto-select phrase after hold threshold
      if (gazeHoldTime >= phraseThreshold) {
        handlePhraseSelect(selectedPhrase);
        setGazeHoldTime(0);
        setSelectedPhrase(null);
      }
    } else {
      setGazeHoldTime(0);
      setSelectedPhrase(null);
    }
  }, [gazeData, gazeHoldTime, selectedPhrase]);
  
  const fetchPredictedPhrases = async (context) => {
    try {
      const response = await fetch('http://127.0.0.1:8007/lm/suggest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ context, k: 5 })
      });
      const data = await response.json();
      setPredictedPhrases(data.suggestions);
    } catch (error) {
      console.error('Failed to fetch phrases:', error);
    }
  };
  
  return (
    <div className="phrase-screen">
      <div className="phrase-header">
        <h2>Phrase Prediction</h2>
        <div className="context-display">
          <textarea 
            value={currentContext}
            onChange={(e) => setCurrentContext(e.target.value)}
            placeholder="Start typing or use gaze keyboard..."
          />
        </div>
      </div>
      
      <div className="predicted-phrases">
        <h3>Suggested Phrases:</h3>
        <div className="phrase-grid">
          {predictedPhrases.map((phrase, index) => (
            <div
              key={index}
              className={`phrase-item ${selectedPhrase === index ? 'selected' : ''}`}
              style={{
                backgroundColor: selectedPhrase === index 
                  ? `rgba(0, 255, 0, ${Math.min(gazeHoldTime / phraseThreshold, 1)})`
                  : 'white'
              }}
            >
              <span className="phrase-text">{phrase}</span>
              {selectedPhrase === index && (
                <div className="hold-progress">
                  <div 
                    className="progress-bar" 
                    style={{width: `${(gazeHoldTime / phraseThreshold) * 100}%`}}
                  ></div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
      
      <div className="phrase-controls">
        <button onClick={() => setAppState('keyboard')}>Back to Keyboard</button>
        <button onClick={() => setAppState('calibration')}>Recalibrate</button>
      </div>
    </div>
  );
};
```

## ⏱️ **Timing Configuration**

### **Calibration Timing:**
- **Total Time**: 30 seconds
- **Per Point**: 6 seconds each (5 points)
- **Auto-advance**: Automatically moves to next point
- **Timeout**: If not completed, moves to keyboard anyway

### **Key Selection Timing:**
- **Hold Threshold**: 1.5 seconds
- **Visual Feedback**: Progress bar shows hold progress
- **Blink Protection**: Selection paused during blinks

### **Phrase Selection Timing:**
- **Hold Threshold**: 2 seconds (longer for phrases)
- **Visual Feedback**: Progress bar and color change
- **Context Updates**: Real-time phrase prediction

## 🎨 **Visual Feedback System**

### **Gaze Indicators:**
- **Cursor**: Green dot showing gaze position
- **Hover Effects**: Keys/phrases highlight on gaze
- **Progress Bars**: Show hold time progress
- **Blink Warnings**: Visual alerts for blink detection

### **Color Coding:**
- **Green**: Gaze position and selected items
- **Red**: Blink warnings and errors
- **Blue**: Progress indicators
- **Gray**: Inactive/unselected items

## 🔧 **State Management**

### **Global State:**
- `appState`: Current screen (calibration/keyboard/phrases)
- `gazeData`: Real-time gaze information
- `calibrationData`: Calibration results
- `userInput`: Current text input

### **Local State:**
- `selectedKey`: Currently hovered keyboard key
- `selectedPhrase`: Currently hovered phrase
- `gazeHoldTime`: Time spent gazing at item
- `timeRemaining`: Calibration countdown

## 📱 **Responsive Design**

### **Screen Adaptations:**
- **Desktop**: Full keyboard layout
- **Tablet**: Condensed keyboard
- **Mobile**: Single-row keyboard
- **Accessibility**: Large touch targets, high contrast

## 🔗 **API Integration**

### **Backend Endpoints:**
- `ws://127.0.0.1:8007/ws/gaze` - Real-time gaze data
- `POST /lm/suggest` - Phrase prediction
- `POST /calibration` - Calibration data storage
- `GET /health` - System status

This architecture provides a complete gaze-controlled interface with proper timing controls, visual feedback, and seamless integration with your backend services.



