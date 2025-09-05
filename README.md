# Hand Gesture Detection

This Python program uses computer vision to detect and recognize hand gestures in real-time using your webcam. It features advanced gesture recognition, recording capabilities, real-time analytics, system volume control, and application launching.

## Features

### Application Control
- Press 'a' to toggle application control mode
- Hold gestures for 2 seconds to launch applications:
  - Point → Web Browser
  - Peace Sign → Calculator
  - Three Fingers → Notepad
  - Four Fingers → Paint
  - Open Palm → File Explorer
- Visual progress indicator while holding gestures
- 3-second cooldown between app launches
- Safe error handling for missing applications

### Volume Control
- Press 'v' to toggle volume control mode
- Pinch your thumb and index finger together
- Move your pinched fingers up/down to adjust system volume
- Current volume level is displayed on screen
- Works in real-time with smooth transitions

### Gesture Recognition
Basic Gestures:
- Open Palm (all fingers extended)
- Closed Fist (all fingers closed)
- Peace Sign (index and middle fingers extended)
- Point (index finger only)
- Three Fingers
- Four Fingers
- Thumbs Up/Down
- OK Sign (thumb and index finger circle)
- Pinch (thumb and index finger close)

Dynamic Gestures:
- Wave (horizontal hand movement)

### Counting Mode
- Press 'c' to toggle counting mode
- Shows the total number of extended fingers from both hands (0-10)
- Counts both fingers and thumb positions

### Recording and Capture
- Screenshot capture (press 's')
- Video recording (press 'r')
- Saves files with timestamps in 'output' directory

### Analytics and Visualization
- FPS counter (toggle with 'f')
- Hand distance estimation
- Clear gesture labels with black backgrounds
- Custom color schemes for better visibility
- Support for multiple hand detection

## Requirements

- Python 3.7 or higher
- Webcam
- Windows OS (for volume control and app launching)
- Required Python packages (listed in requirements.txt)

## Installation

1. Clone or download this repository
2. Install the required packages:
```bash
pip install -r requirements.txt
pip install pycaw comtypes
```

## Usage

1. Run the program:
```bash
python hand_gesture_detection.py
```

2. Controls:
   - 'a': Toggle application control mode
   - 'v': Toggle volume control mode
   - 'c': Toggle counting mode
   - 'r': Toggle video recording
   - 's': Take screenshot
   - 'f': Toggle FPS display
   - 'q': Quit program

3. Application Control:
   - Toggle app control mode with 'a'
   - Make and hold one of the mapped gestures
   - Hold the gesture for 2 seconds to launch the app
   - Watch the progress indicator while holding
   - Wait for 3 seconds between launches

4. Other Features:
   - Volume control with pinch gesture
   - Hand gesture recognition
   - Finger counting
   - Recording and screenshots
   - Performance monitoring

## Notes

- Make sure you have good lighting for better detection
- Keep your hand within the camera frame
- The program works best when your hand is clearly visible and facing the camera
- For app control, hold gestures steady for the full 2 seconds
- For volume control, make sure your pinch gesture is clear and stable
- Screenshots and recordings are saved in the 'output' directory
- The program can detect up to two hands simultaneously
- Some features require Windows OS (volume control, app launching) 