# GazeTrack Frontend App Explanation

## 🎯 **App Overview**
A gaze-controlled interface for disabled students to interact with digital keyboards and phrase prediction using eye tracking technology. The app automatically advances through screens after reasonable time limits to ensure smooth user experience.

## 🏗️ **App Flow & Timing**

### **1. Calibration Screen (30 seconds total)**
```
┌─────────────────────────────────────────────────────────┐
│                    Calibration Screen                   │
├─────────────────────────────────────────────────────────┤
│  Time Remaining: 30s → 29s → 28s → ... → 0s           │
│                                                         │
│  Point 1 (Center):     [████████████] 6s               │
│  Point 2 (Top-Left):   [████████████] 6s               │
│  Point 3 (Top-Right):  [████████████] 6s               │
│  Point 4 (Bot-Left):   [████████████] 6s               │
│  Point 5 (Bot-Right):  [████████████] 6s               │
│                                                         │
│  Auto-advance: Automatically moves to keyboard after   │
│  30 seconds regardless of completion status            │
└─────────────────────────────────────────────────────────┘
```

**What Happens:**
- User looks at 5 calibration points (center, 4 corners)
- Each point gets 6 seconds
- Visual countdown timer shows remaining time
- **Auto-advance**: After 30 seconds total, automatically moves to keyboard screen
- **No manual intervention needed** - app handles timing

### **2. Keyboard Screen (Continuous use)**
```
┌─────────────────────────────────────────────────────────┐
│                    Keyboard Screen                      │
├─────────────────────────────────────────────────────────┤
│  Current Input: "Hello Wor"                            │
│                                                         │
│  Q W E R T Y U I O P                                  │
│  A S D F G H J K L                                     │
│  Z X C V B N M                                         │
│  [SPACE] [BACK] [ENTER]                                │
│                                                         │
│  Gaze Hold Time: 1.5 seconds to select a key          │
│  Visual Progress: [████████████████████] 100%          │
│                                                         │
│  [Phrase Prediction] [Recalibrate]                     │
└─────────────────────────────────────────────────────────┘
```

**Key Selection Process:**
1. **Gaze Detection**: User looks at a key
2. **Hold Timer**: Visual progress bar shows hold time
3. **Selection**: After 1.5 seconds, key is automatically pressed
4. **Feedback**: Key highlights and input updates
5. **Blink Protection**: Timer pauses during blinks

### **3. Phrase Prediction Screen (Continuous use)**
```
┌─────────────────────────────────────────────────────────┐
│                 Phrase Prediction Screen                │
├─────────────────────────────────────────────────────────┤
│  Current Context: "Hello world, I want to"             │
│                                                         │
│  Suggested Phrases:                                     │
│  ┌─────────────────────────────────────────────────┐   │
│  │ "go to the store"          [████████████] 2.0s  │   │
│  └─────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────┐   │
│  │ "buy some groceries"       [████████] 1.2s     │   │
│  └─────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────┐   │
│  │ "visit my friend"         [████] 0.8s          │   │
│  └─────────────────────────────────────────────────┘   │
│                                                         │
│  Gaze Hold Time: 2.0 seconds to select a phrase        │
│  [Back to Keyboard] [Recalibrate]                      │
└─────────────────────────────────────────────────────────┘
```

**Phrase Selection Process:**
1. **Context Input**: User types or uses keyboard to build context
2. **Real-time Prediction**: GPT-2 generates phrase suggestions
3. **Gaze Selection**: User looks at desired phrase
4. **Hold Timer**: 2.0 seconds to select phrase
5. **Auto-insert**: Selected phrase automatically added to input

## ⏱️ **Timing Configuration**

### **Calibration Timing (30 seconds total)**
```javascript
const CALIBRATION_CONFIG = {
  totalTime: 30000,        // 30 seconds total
  pointsPerSecond: 6,      // 6 seconds per calibration point
  autoAdvance: true,       // Automatically move to keyboard
  points: [
    { position: 'center', duration: 6000 },
    { position: 'top-left', duration: 6000 },
    { position: 'top-right', duration: 6000 },
    { position: 'bottom-left', duration: 6000 },
    { position: 'bottom-right', duration: 6000 }
  ]
};
```

### **Key Selection Timing (1.5 seconds)**
```javascript
const KEYBOARD_CONFIG = {
  holdThreshold: 1500,     // 1.5 seconds to select key
  blinkProtection: true,   // Pause timer during blinks
  visualFeedback: true,    // Show progress bar
  autoSelect: true         // Automatically select after threshold
};
```

### **Phrase Selection Timing (2.0 seconds)**
```javascript
const PHRASE_CONFIG = {
  holdThreshold: 2000,     // 2.0 seconds to select phrase
  blinkProtection: true,   // Pause timer during blinks
  visualFeedback: true,    // Show progress bar
  autoSelect: true         // Automatically select after threshold
};
```

## 🎮 **User Experience Flow**

### **Step 1: App Startup**
```
User opens app → Calibration screen appears → 30-second countdown begins
```

### **Step 2: Calibration (30 seconds)**
```
User looks at calibration dots → App tracks eye movement → 
Timer counts down → After 30s, automatically moves to keyboard
```

### **Step 3: Keyboard Use (Continuous)**
```
User looks at keys → 1.5s hold timer → Key selected → 
Input updates → User continues typing
```

### **Step 4: Phrase Prediction (Optional)**
```
User clicks "Phrase Prediction" → Types context → 
GPT-2 generates suggestions → User gazes at phrase → 
2.0s hold timer → Phrase inserted
```

## 🔧 **Technical Implementation**

### **Calibration Component**
```javascript
const CalibrationScreen = () => {
  const [timeRemaining, setTimeRemaining] = useState(30);
  const [currentPoint, setCurrentPoint] = useState(0);
  
  // Auto-advance timer
  useEffect(() => {
    if (timeRemaining > 0) {
      const timer = setTimeout(() => {
        setTimeRemaining(timeRemaining - 1);
      }, 1000);
      return () => clearTimeout(timer);
    } else {
      // Auto-advance to keyboard after 30 seconds
      navigateToKeyboard();
    }
  }, [timeRemaining]);
  
  // Auto-advance calibration points
  useEffect(() => {
    const pointTimer = setTimeout(() => {
      setCurrentPoint(prev => prev + 1);
    }, 6000); // 6 seconds per point
    return () => clearTimeout(pointTimer);
  }, [currentPoint]);
  
  return (
    <div className="calibration-screen">
      <div className="countdown">Time: {timeRemaining}s</div>
      <div className="calibration-dot" style={getCurrentPointPosition()} />
      <div className="progress-bar">
        <div style={{width: `${(currentPoint / 5) * 100}%`}} />
      </div>
    </div>
  );
};
```

### **Keyboard Component**
```javascript
const KeyboardScreen = () => {
  const [selectedKey, setSelectedKey] = useState(null);
  const [holdTime, setHoldTime] = useState(0);
  const [currentInput, setCurrentInput] = useState('');
  
  // Key selection with 1.5s hold timer
  useEffect(() => {
    if (gazeData && !gazeData.blink) {
      const hoveredKey = getHoveredKey(gazeData.x, gazeData.y);
      
      if (hoveredKey === selectedKey) {
        setHoldTime(prev => prev + 100);
        
        // Auto-select after 1.5 seconds
        if (holdTime >= 1500) {
          handleKeyPress(selectedKey);
          setHoldTime(0);
          setSelectedKey(null);
        }
      } else {
        setSelectedKey(hoveredKey);
        setHoldTime(0);
      }
    } else {
      setHoldTime(0);
      setSelectedKey(null);
    }
  }, [gazeData, holdTime, selectedKey]);
  
  return (
    <div className="keyboard-screen">
      <div className="input-display">{currentInput}</div>
      <div className="keyboard-grid">
        {keyboardLayout.map((row, rowIndex) => (
          <div key={rowIndex} className="keyboard-row">
            {row.map((key, keyIndex) => (
              <div
                key={keyIndex}
                className={`key ${selectedKey === `${rowIndex}-${keyIndex}` ? 'selected' : ''}`}
                style={{
                  backgroundColor: selectedKey === `${rowIndex}-${keyIndex}` 
                    ? `rgba(0, 255, 0, ${Math.min(holdTime / 1500, 1)})`
                    : 'white'
                }}
              >
                <span className="key-text">{key}</span>
                {selectedKey === `${rowIndex}-${keyIndex}` && (
                  <div className="hold-progress">
                    <div style={{width: `${(holdTime / 1500) * 100}%`}} />
                  </div>
                )}
              </div>
            ))}
          </div>
        ))}
      </div>
      <button onClick={() => navigateToPhrases()}>Phrase Prediction</button>
    </div>
  );
};
```

### **Phrase Prediction Component**
```javascript
const PhrasePredictionScreen = () => {
  const [predictedPhrases, setPredictedPhrases] = useState([]);
  const [selectedPhrase, setSelectedPhrase] = useState(null);
  const [holdTime, setHoldTime] = useState(0);
  const [currentContext, setCurrentContext] = useState('');
  
  // Phrase selection with 2.0s hold timer
  useEffect(() => {
    if (gazeData && !gazeData.blink) {
      const hoveredPhrase = getHoveredPhrase(gazeData.x, gazeData.y);
      
      if (hoveredPhrase === selectedPhrase) {
        setHoldTime(prev => prev + 100);
        
        // Auto-select after 2.0 seconds
        if (holdTime >= 2000) {
          handlePhraseSelect(selectedPhrase);
          setHoldTime(0);
          setSelectedPhrase(null);
        }
      } else {
        setSelectedPhrase(hoveredPhrase);
        setHoldTime(0);
      }
    } else {
      setHoldTime(0);
      setSelectedPhrase(null);
    }
  }, [gazeData, holdTime, selectedPhrase]);
  
  // Fetch phrase suggestions
  useEffect(() => {
    if (currentContext.length > 0) {
      fetchPhraseSuggestions(currentContext);
    }
  }, [currentContext]);
  
  return (
    <div className="phrase-screen">
      <div className="context-input">
        <textarea 
          value={currentContext}
          onChange={(e) => setCurrentContext(e.target.value)}
          placeholder="Start typing or use gaze keyboard..."
        />
      </div>
      
      <div className="predicted-phrases">
        {predictedPhrases.map((phrase, index) => (
          <div
            key={index}
            className={`phrase-item ${selectedPhrase === index ? 'selected' : ''}`}
            style={{
              backgroundColor: selectedPhrase === index 
                ? `rgba(0, 255, 0, ${Math.min(holdTime / 2000, 1)})`
                : 'white'
            }}
          >
            <span className="phrase-text">{phrase}</span>
            {selectedPhrase === index && (
              <div className="hold-progress">
                <div style={{width: `${(holdTime / 2000) * 100}%`}} />
              </div>
            )}
          </div>
        ))}
      </div>
      
      <button onClick={() => navigateToKeyboard()}>Back to Keyboard</button>
    </div>
  );
};
```

## 🎨 **Visual Feedback System**

### **Calibration Feedback**
- **Countdown Timer**: Shows remaining time (30s → 0s)
- **Calibration Dot**: Moves to different positions
- **Progress Bar**: Shows completion percentage
- **Instructions**: Text telling user where to look

### **Keyboard Feedback**
- **Key Highlighting**: Green overlay on hovered key
- **Hold Progress**: Progress bar showing 1.5s countdown
- **Input Display**: Shows current typed text
- **Blink Warning**: Alert when blink detected

### **Phrase Feedback**
- **Phrase Highlighting**: Green overlay on hovered phrase
- **Hold Progress**: Progress bar showing 2.0s countdown
- **Context Display**: Shows current input context
- **Real-time Updates**: Phrases update as user types

## 🚀 **Auto-Advance Features**

### **Calibration Auto-Advance**
- **30-second total timer** - automatically moves to keyboard
- **6-second per point** - automatically moves to next calibration point
- **No manual intervention** - app handles all timing

### **Key Selection Auto-Advance**
- **1.5-second hold timer** - automatically selects key
- **Blink protection** - timer pauses during blinks
- **Visual progress** - user sees selection progress

### **Phrase Selection Auto-Advance**
- **2.0-second hold timer** - automatically selects phrase
- **Blink protection** - timer pauses during blinks
- **Visual progress** - user sees selection progress

This design ensures a smooth, accessible experience where users don't need to manually navigate between screens - the app handles timing automatically while providing clear visual feedback for all interactions.



