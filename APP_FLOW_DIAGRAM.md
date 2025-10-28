# GazeTrack App Flow Diagram

## 🔄 **Application Flow**

```
┌─────────────────┐
│   App Startup   │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│  Calibration    │ ◄─── 30 seconds total
│  Screen         │      (6 sec per point)
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   Keyboard      │ ◄─── Gaze hold: 1.5s
│   Screen        │      Blink protection
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   Phrase        │ ◄─── Gaze hold: 2s
│   Prediction    │      Real-time updates
└─────────┬───────┘
          │
          └─────────┐
                    │
                    ▼
            ┌───────────────┐
            │ Navigation    │
            │ Between       │
            │ Screens       │
            └───────────────┘
```

## 🎯 **Screen Transitions**

### **Calibration → Keyboard**
- **Trigger**: 30-second timeout OR manual completion
- **Condition**: All 5 calibration points completed
- **Action**: Store calibration data, start keyboard

### **Keyboard → Phrase Prediction**
- **Trigger**: User clicks "Phrase Prediction" button
- **Condition**: User wants to use phrase suggestions
- **Action**: Load current context, fetch predictions

### **Phrase Prediction → Keyboard**
- **Trigger**: User clicks "Back to Keyboard" button
- **Condition**: User wants to return to typing
- **Action**: Return to keyboard with current context

### **Any Screen → Calibration**
- **Trigger**: User clicks "Recalibrate" button
- **Condition**: User wants to recalibrate gaze tracking
- **Action**: Reset calibration, restart process

## ⏱️ **Timing Architecture**

### **Calibration Timing**
```
Point 1 (Center):    [████████████] 6s
Point 2 (Top-Left):  [████████████] 6s
Point 3 (Top-Right): [████████████] 6s
Point 4 (Bot-Left):  [████████████] 6s
Point 5 (Bot-Right): [████████████] 6s
Total:               [████████████████████████████████████] 30s
```

### **Key Selection Timing**
```
Gaze Detection:  [████████████████████████████████████] 1.5s
Visual Feedback: [████████████████████████████████████] Progress bar
Selection:       [████████████████████████████████████] Key pressed
```

### **Phrase Selection Timing**
```
Gaze Detection:  [████████████████████████████████████████████] 2.0s
Visual Feedback: [████████████████████████████████████████████] Progress bar
Selection:       [████████████████████████████████████████████] Phrase added
```

## 🎮 **User Interaction Patterns**

### **Gaze-Based Selection**
1. **Hover**: User looks at target (key/phrase)
2. **Hold**: Visual feedback shows progress
3. **Select**: Auto-selection after threshold
4. **Feedback**: Confirmation of selection

### **Blink Protection**
1. **Detect**: System detects blink
2. **Pause**: Selection timer pauses
3. **Resume**: Timer resumes when blink ends
4. **Protect**: Prevents accidental selections

### **Navigation**
1. **Button Gaze**: Look at navigation button
2. **Hold**: 1.5s hold to activate
3. **Transition**: Move to new screen
4. **State**: Preserve user context

## 🔧 **Technical Components**

### **WebSocket Connection**
```
Frontend ←→ WebSocket ←→ Backend
   ↓           ↓           ↓
Gaze Data  Real-time  Gaze Processing
Display    Updates    MediaPipe/AI
```

### **State Management**
```
App State → Screen State → Component State
    ↓           ↓              ↓
Navigation   Calibration    Gaze Data
Context      Keyboard       Selection
Settings     Phrases       Timing
```

### **API Integration**
```
Frontend → HTTP/WebSocket → Backend
   ↓           ↓              ↓
UI Events   Real-time      GPT-2 Model
Gaze Data   Updates        Calibration
Context     Streaming      Storage
```

## 🎨 **Visual Feedback System**

### **Gaze Tracking**
- **Green Dot**: Current gaze position
- **Hover Highlight**: Target under gaze
- **Progress Bar**: Hold time progress
- **Blink Warning**: Blink detection alert

### **Screen States**
- **Calibration**: Dot movement, instructions
- **Keyboard**: Key highlighting, input display
- **Phrases**: Phrase highlighting, context display

### **Error Handling**
- **Connection Lost**: Reconnection attempt
- **Calibration Failed**: Retry option
- **Gaze Lost**: Fallback to manual input

This architecture ensures a smooth, accessible experience for disabled students using gaze tracking technology.



