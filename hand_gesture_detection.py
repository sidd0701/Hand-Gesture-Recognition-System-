import cv2
import mediapipe as mp
import numpy as np
import math
import time
from datetime import datetime
import os
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import pyautogui
import win32api
import win32con
from virtual_keyboard import VirtualKeyboard  # Import the virtual keyboard class
import speech_recognition as sr
import threading
import queue
import pyttsx3

class VoiceAssistant:
    def __init__(self):
        try:
            print("Initializing voice assistant...")
            
            # Initialize recognizer
            print("Setting up speech recognizer...")
            self.recognizer = sr.Recognizer()
            
            # List available microphones
            print("\nAvailable microphones:")
            mics = sr.Microphone.list_microphone_names()
            for i, mic in enumerate(mics):
                print(f"{i}: {mic}")
            
            # Try to use the default microphone
            print("\nTrying to initialize microphone...")
            try:
                self.microphone = sr.Microphone()
                print("Default microphone initialized successfully")
            except Exception as e:
                print(f"Error with default microphone: {e}")
                # Try to use the first available microphone
                try:
                    self.microphone = sr.Microphone(device_index=0)
                    print("Using first available microphone")
                except Exception as e:
                    print(f"Error initializing any microphone: {e}")
                    raise
            
            # Initialize text-to-speech engine
            print("\nInitializing text-to-speech engine...")
            self.engine = pyttsx3.init()
            
            # Set up command processing
            self.command_queue = queue.Queue()
            self.is_listening = False
            self.listening_thread = None
            self.last_error_time = 0
            self.error_cooldown = 3
            self.confidence_threshold = 0.6  # Lowered threshold for better recognition
            
            # Adjust voice properties
            print("Configuring voice properties...")
            voices = self.engine.getProperty('voices')
            self.engine.setProperty('rate', 150)
            self.engine.setProperty('volume', 0.9)
            
            # Calibrate microphone
            print("\nCalibrating microphone (this may take a few seconds)...")
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
                print(f"Energy threshold set to: {self.recognizer.energy_threshold}")
            
            # More aggressive noise settings
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.energy_threshold = 2000  # Lower threshold for better sensitivity
            self.recognizer.dynamic_energy_adjustment_damping = 0.15
            self.recognizer.dynamic_energy_ratio = 1.5
            self.recognizer.pause_threshold = 0.5  # Shorter pause threshold
            
            print("\nVoice Assistant initialized successfully!")
            self.speak("Voice assistant is ready")
            
        except Exception as e:
            print(f"\nError initializing Voice Assistant: {e}")
            raise

    def start_listening(self):
        """Start listening for voice commands in a separate thread"""
        try:
            if not self.is_listening:
                print("\nStarting voice recognition...")
                self.is_listening = True
                self.listening_thread = threading.Thread(target=self._listen_for_commands)
                self.listening_thread.daemon = True
                self.listening_thread.start()
                self.speak("Voice assistant activated and listening")
                print("Voice Assistant started listening")
        except Exception as e:
            print(f"Error starting voice recognition: {e}")
    
    def stop_listening(self):
        """Stop listening for voice commands"""
        try:
            if self.is_listening:
                print("\nStopping voice recognition...")
                self.is_listening = False
                if self.listening_thread:
                    self.listening_thread.join(timeout=1)
                self.speak("Voice assistant deactivated")
                print("Voice Assistant stopped listening")
        except Exception as e:
            print(f"Error stopping voice recognition: {e}")
    
    def speak(self, text):
        """Convert text to speech with error handling"""
        try:
            print(f"Assistant: {text}")
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"Error in text-to-speech: {e}")
    
    def _listen_for_commands(self):
        """Continuously listen for voice commands with improved error handling"""
        while self.is_listening:
            try:
                print("\nListening for commands...")
                with self.microphone as source:
                    print("Listening...")
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=5)
                    print("Audio captured, processing...")
                
                try:
                    print("Recognizing speech...")
                    # Try offline recognition first
                    try:
                        result = self.recognizer.recognize_sphinx(audio)
                        print("Using offline recognition")
                    except:
                        # Fall back to Google's recognizer
                        result = self.recognizer.recognize_google(audio, language='en-US')
                        print("Using Google recognition")
                    
                    print(f"Heard: '{result}'")
                    
                    # Check for commands
                    command_found = False
                    for key, value in self.commands.items():
                        if key in result.lower():
                            print(f"Command found: {key}")
                            self.command_queue.put(value)
                            self.speak(f"Executing {key}")
                            command_found = True
                            break
                    
                    if not command_found:
                        print("No command found in speech")
                        current_time = time.time()
                        if current_time - self.last_error_time > self.error_cooldown:
                            self.speak("Command not recognized, please try again")
                            self.last_error_time = current_time
                    
                except sr.UnknownValueError:
                    print("Speech not understood")
                except sr.RequestError as e:
                    print(f"Could not request results from speech recognition service: {e}")
                    current_time = time.time()
                    if current_time - self.last_error_time > self.error_cooldown:
                        self.speak("Speech recognition service error, please try again")
                        self.last_error_time = current_time
                    
            except Exception as e:
                print(f"Error in voice recognition loop: {e}")
                current_time = time.time()
                if current_time - self.last_error_time > self.error_cooldown:
                    self.last_error_time = current_time
                time.sleep(1)

class HandGestureDetector:
    def __init__(self):
        # Initialize mediapipe hands module
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Mode flags
        self.counting_mode = False
        self.recording = False
        self.show_fps = True
        self.volume_mode = False
        self.mouse_mode = False
        self.drawing_mode = False
        self.keyboard_mode = False  # New keyboard mode flag
        self.voice_mode = False  # New voice assistant mode flag
        
        # Mouse control variables
        self.smoothing = 0.5  # Reduced smoothing for more responsive movement
        self.prev_x, self.prev_y = None, None  # Initialize as None
        self.click_cooldown = 0.3
        self.last_click_time = 0
        self.mouse_precision_mode = False
        self.precision_scale = 0.5
        
        # Drawing mode variables
        self.drawing_color = (0, 255, 0)  # Default green
        self.brush_size = 5
        self.canvas = None
        self.drawing_points = []
        self.current_path = []
        
        # Screen dimensions for mouse control
        try:
            self.screen_width, self.screen_height = pyautogui.size()
            print(f"Screen size detected: {self.screen_width}x{self.screen_height}")
        except Exception as e:
            print(f"Error getting screen size: {e}")
            self.screen_width, self.screen_height = 1920, 1080  # Default fallback
        
        # Disable pyautogui fail-safe and pause
        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0
        
        # FPS calculation
        self.prev_frame_time = 0
        self.new_frame_time = 0
        
        # Recording setup
        self.out = None
        self.recording_start_time = None
        
        # Create output directory for screenshots and recordings
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Initialize audio controller
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        self.volume = cast(interface, POINTER(IAudioEndpointVolume))
        self.volume_range = self.volume.GetVolumeRange()
        
        # Visualization colors (BGR format)
        self.colors = {
            'landmark_color': (0, 255, 0),
            'connection_color': (255, 0, 0),
            'text_color': (0, 255, 0),
            'background_color': (0, 0, 0),
            'fps_color': (255, 255, 255),
            'volume_color': (255, 0, 255)
        }
        
        # Previous hand positions for dynamic gesture detection
        self.prev_landmarks = None
        self.gesture_buffer = []
        self.gesture_buffer_size = 10
        
        # Window size control
        self.window_scale = 1.0
        self.min_scale = 0.5
        self.max_scale = 2.0
        self.scale_step = 0.1
        
        # Default window size
        self.default_width = 640
        self.default_height = 480
        
        # Initialize virtual keyboard and voice assistant
        self.virtual_keyboard = VirtualKeyboard()
        self.voice_assistant = VoiceAssistant()

    def calculate_distance(self, point1, point2):
        """Calculate the distance between two points"""
        return math.sqrt((point1.x - point2.x)**2 + (point1.y - point2.y)**2)

    def calculate_hand_distance(self, hand_landmarks):
        """Calculate approximate distance of hand from camera"""
        # Use the size of the hand to estimate distance
        wrist = hand_landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
        middle_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        hand_size = self.calculate_distance(wrist, middle_tip)
        # Convert to a rough distance metric (larger number = closer to camera)
        return int(1 / hand_size * 100)

    def detect_dynamic_gesture(self, hand_landmarks):
        """Detect dynamic gestures based on hand movement"""
        if self.prev_landmarks is None:
            self.prev_landmarks = hand_landmarks
            return None

        # Calculate movement
        wrist = hand_landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
        prev_wrist = self.prev_landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
        
        # Calculate movement vector
        movement_x = wrist.x - prev_wrist.x
        movement_y = wrist.y - prev_wrist.y
        
        # Update previous landmarks
        self.prev_landmarks = hand_landmarks
        
        # Detect wave gesture
        if abs(movement_x) > 0.02 and abs(movement_y) < 0.01:
            self.gesture_buffer.append("wave")
        else:
            self.gesture_buffer.append("none")
        
        # Keep buffer size fixed
        if len(self.gesture_buffer) > self.gesture_buffer_size:
            self.gesture_buffer.pop(0)
        
        # Check if enough wave movements in buffer
        if self.gesture_buffer.count("wave") > self.gesture_buffer_size * 0.6:
            self.gesture_buffer = []  # Reset buffer
            return "Wave"
            
        return None

    def is_finger_extended(self, finger_tip, finger_pip, finger_mcp, palm_center):
        """Check if a finger is extended"""
        tip_to_pip = self.calculate_distance(finger_tip, finger_pip)
        pip_to_palm = self.calculate_distance(finger_pip, palm_center)
        is_extended = (finger_tip.y < finger_pip.y) and (tip_to_pip > pip_to_palm * 0.3)
        return is_extended

    def set_volume(self, hand_landmarks):
        """Control system volume based on hand position"""
        if not hand_landmarks:
            return
            
        # Get thumb and index finger positions
        thumb_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        
        # Calculate distance between thumb and index
        distance = self.calculate_distance(thumb_tip, index_tip)
        
        # Check if fingers are pinched (close together)
        if distance < 0.05:
            # Use vertical position of pinch point to control volume
            # Convert y position (0-1) to volume range
            vol = np.interp(index_tip.y, [0, 1], [0, -65.25])
            self.volume.SetMasterVolumeLevel(vol, None)
            return True, int(np.interp(vol, [-65.25, 0], [0, 100]))
        
        return False, None

    def detect_gesture(self, hand_landmarks):
        """Detect the gesture based on hand landmarks"""
        if not hand_landmarks:
            return "No gesture detected"
            
        # Get landmarks
        thumb_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
        thumb_ip = hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_IP]
        thumb_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_MCP]
        
        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        index_pip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_PIP]
        index_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_MCP]
        
        middle_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        middle_pip = hand_landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP]
        middle_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
        
        ring_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.RING_FINGER_TIP]
        ring_pip = hand_landmarks.landmark[self.mp_hands.HandLandmark.RING_FINGER_PIP]
        ring_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.RING_FINGER_MCP]
        
        pinky_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.PINKY_TIP]
        pinky_pip = hand_landmarks.landmark[self.mp_hands.HandLandmark.PINKY_PIP]
        pinky_mcp = hand_landmarks.landmark[self.mp_hands.HandLandmark.PINKY_MCP]

        # Calculate palm center
        wrist = hand_landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
        palm_center = type('Point', (), {
            'x': (index_mcp.x + pinky_mcp.x) / 2,
            'y': (index_mcp.y + pinky_mcp.y) / 2
        })()

        # Check fingers
        is_thumb_extended = thumb_tip.x > index_pip.x if wrist.x < index_mcp.x else thumb_tip.x < index_pip.x
        is_index_extended = self.is_finger_extended(index_tip, index_pip, index_mcp, palm_center)
        is_middle_extended = self.is_finger_extended(middle_tip, middle_pip, middle_mcp, palm_center)
        is_ring_extended = self.is_finger_extended(ring_tip, ring_pip, ring_mcp, palm_center)
        is_pinky_extended = self.is_finger_extended(pinky_tip, pinky_pip, pinky_mcp, palm_center)

        fingers_extended = [
            is_index_extended,
            is_middle_extended,
            is_ring_extended,
            is_pinky_extended
        ]

        # Check for dynamic gestures
        dynamic_gesture = self.detect_dynamic_gesture(hand_landmarks)
        if dynamic_gesture:
            return dynamic_gesture

        # Check for volume control
        if self.volume_mode:
            is_controlling, volume_level = self.set_volume(hand_landmarks)
            if is_controlling:
                return f"Volume: {volume_level}%"

        # Counting mode
        if self.counting_mode:
            count = sum(fingers_extended) + (1 if is_thumb_extended else 0)
            return f"Number: {count}"

        # Static gestures
        thumb_index_distance = self.calculate_distance(thumb_tip, index_tip)
        is_ok_sign = thumb_index_distance < 0.1 and not is_middle_extended
        
        # Detect pinch gesture
        is_pinch = thumb_index_distance < 0.05
        
        # New gestures
        if all(fingers_extended):
            return "Open Palm"
        elif not any(fingers_extended) and not is_thumb_extended:
            return "Closed Fist"
        elif is_index_extended and is_middle_extended and not is_ring_extended and not is_pinky_extended:
            return "Peace Sign"
        elif not any(fingers_extended):
            if is_thumb_extended:
                return "Thumbs Up" if thumb_tip.y < thumb_ip.y else "Thumbs Down"
        elif is_ok_sign:
            return "OK Sign"
        elif is_pinch:
            return "Pinch"
        elif is_index_extended and not is_middle_extended and not is_ring_extended and not is_pinky_extended:
            return "Point"
        elif is_index_extended and not is_middle_extended and not is_ring_extended and is_pinky_extended:
            return "Rock On"
        elif is_index_extended and is_middle_extended and is_ring_extended and not is_pinky_extended:
            return "Three Fingers"
        elif is_index_extended and is_thumb_extended and not is_middle_extended and not is_ring_extended and not is_pinky_extended:
            return "Gun Sign"
        elif all(fingers_extended) and is_thumb_extended:
            return "High Five"
        elif is_pinky_extended and is_thumb_extended:
            return "Call Me"
        
        return "Unknown Gesture"

    def handle_mouse_control(self, hand_landmarks, frame_shape):
        """Control mouse with hand gestures"""
        try:
            if not hand_landmarks:
                return

            # Get finger positions
            index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            thumb_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
            middle_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
            middle_pip = hand_landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP]

            # Check for precision mode (middle finger extended)
            self.mouse_precision_mode = middle_tip.y < middle_pip.y

            # Convert coordinates with bounds checking
            x, y = self.get_mouse_coordinates(index_tip)

            # Initialize previous positions if needed
            if self.prev_x is None:
                self.prev_x, self.prev_y = x, y

            # Apply smoothing with bounds checking
            smoothing = self.smoothing * (0.3 if self.mouse_precision_mode else 1.0)
            x = int(self.prev_x + (x - self.prev_x) * smoothing)
            y = int(self.prev_y + (y - self.prev_y) * smoothing)

            # Ensure coordinates are within screen bounds
            x = max(0, min(x, self.screen_width - 1))
            y = max(0, min(y, self.screen_height - 1))

            # Update previous positions
            self.prev_x, self.prev_y = x, y

            # Move mouse using pyautogui as fallback if win32api fails
            try:
                win32api.SetCursorPos((x, y))
            except Exception as e:
                try:
                    pyautogui.moveTo(x, y)
                except Exception as e2:
                    print(f"Mouse movement failed: {e2}")

            # Handle clicking
            self.handle_mouse_click(thumb_tip, index_tip, x, y)

        except Exception as e:
            print(f"Error in mouse control: {e}")

    def get_mouse_coordinates(self, index_tip):
        """Convert hand coordinates to screen coordinates"""
        try:
            if self.mouse_precision_mode:
                # Precision mode: smaller range of motion
                x = int(np.interp(index_tip.x, [0.2, 0.8], [0, self.screen_width]))
                y = int(np.interp(index_tip.y, [0.2, 0.8], [0, self.screen_height]))
            else:
                # Normal mode: full range of motion
                x = int(np.interp(index_tip.x, [0, 1], [0, self.screen_width]))
                y = int(np.interp(index_tip.y, [0, 1], [0, self.screen_height]))
            
            return x, y
        except Exception as e:
            print(f"Error converting coordinates: {e}")
            return self.prev_x or self.screen_width//2, self.prev_y or self.screen_height//2

    def handle_mouse_click(self, thumb_tip, index_tip, x, y):
        """Handle mouse clicking"""
        try:
            # Check for pinch gesture
            if self.calculate_distance(thumb_tip, index_tip) < 0.05:
                current_time = time.time()
                if current_time - self.last_click_time > self.click_cooldown:
                    try:
                        # Try win32api first
                        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, x, y, 0, 0)
                        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, x, y, 0, 0)
                    except Exception:
                        # Fall back to pyautogui
                        try:
                            pyautogui.click(x, y)
                        except Exception as e:
                            print(f"Click failed: {e}")
                    self.last_click_time = current_time
        except Exception as e:
            print(f"Error handling click: {e}")

    def handle_drawing(self, hand_landmarks, frame):
        """Handle drawing mode"""
        if not hand_landmarks:
            return frame
            
        # Initialize canvas if needed
        if self.canvas is None:
            self.canvas = np.zeros_like(frame)
            
        # Get index finger tip position
        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        index_pip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_PIP]
        
        # Convert to pixel coordinates
        h, w, _ = frame.shape
        x, y = int(index_tip.x * w), int(index_tip.y * h)
        
        # Check if finger is raised (drawing) or lowered (not drawing)
        if index_tip.y < index_pip.y:  # Finger is raised
            self.current_path.append((x, y))
            if len(self.current_path) > 1:
                if x >= 0 and y >= 0 and x + self.brush_size < w and y + self.brush_size < h:
                    cv2.line(self.canvas, self.current_path[-2], self.current_path[-1], 
                            self.drawing_color, self.brush_size)
        else:  # Finger is lowered
            if self.current_path:  # End current path
                self.drawing_points.append(self.current_path)
                self.current_path = []
        
        # Combine frame with canvas
        return cv2.addWeighted(frame, 1, self.canvas, 0.5, 0)

    def clear_drawing(self):
        """Clear the drawing canvas"""
        if self.canvas is not None:
            self.canvas.fill(0)
        self.drawing_points = []
        self.current_path = []

    def save_drawing(self):
        """Save the current drawing"""
        if self.canvas is not None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.output_dir, f"drawing_{timestamp}.png")
            cv2.imwrite(filename, self.canvas)
            print(f"Drawing saved: {filename}")

    def resize_frame(self, frame):
        """Resize frame based on scale factor"""
        if self.window_scale != 1.0:
            width = int(self.default_width * self.window_scale)
            height = int(self.default_height * self.window_scale)
            return cv2.resize(frame, (width, height))
        return frame

    def increase_window_size(self):
        """Increase window size"""
        if self.window_scale < self.max_scale:
            self.window_scale += self.scale_step
            print(f"Window scale: {self.window_scale:.1f}x")

    def decrease_window_size(self):
        """Decrease window size"""
        if self.window_scale > self.min_scale:
            self.window_scale -= self.scale_step
            print(f"Window scale: {self.window_scale:.1f}x")

    def handle_keyboard(self, hand_landmarks, frame):
        """Handle virtual keyboard interaction with support for multiple hands"""
        if not hand_landmarks:
            return frame
            
        # Get all finger positions for typing
        finger_positions = []
        
        # Get index finger position from the hand landmarks
        index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        
        # Convert normalized coordinates to pixel coordinates
        h, w, _ = frame.shape
        finger_x = int(index_tip.x * w)
        finger_y = int(index_tip.y * h)
        
        finger_positions.append((finger_x, finger_y))
        
        # Update keyboard with finger position
        return self.virtual_keyboard.draw_keyboard(frame, finger_positions)

    def process_frame(self, frame):
        # Store original frame dimensions if not set
        if not hasattr(self, 'default_width'):
            self.default_width = frame.shape[1]
            self.default_height = frame.shape[0]

        # Set margin for text positioning
        margin_x = 10  # Add margin variable for text positioning
        
        # Calculate FPS
        if self.show_fps:
            self.new_frame_time = time.time()
            fps = 1/(self.new_frame_time-self.prev_frame_time)
            self.prev_frame_time = self.new_frame_time
            fps = int(fps)
            cv2.putText(frame, f"FPS: {fps}", (frame.shape[1]-120, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, self.colors['fps_color'], 2)

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process the frame
        results = self.hands.process(rgb_frame)
        
        # Process hands if detected
        if results.multi_hand_landmarks:
            handedness = results.multi_handedness
            
            for idx, (hand_landmarks, hand_info) in enumerate(zip(results.multi_hand_landmarks, handedness)):
                # Draw landmarks
                self.mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_draw.DrawingSpec(color=self.colors['landmark_color'], thickness=2, circle_radius=4),
                    self.mp_draw.DrawingSpec(color=self.colors['connection_color'], thickness=2)
                )
                
                # Handle different modes
                if self.keyboard_mode:
                    frame = self.handle_keyboard(hand_landmarks, frame)
                elif self.mouse_mode:
                    self.handle_mouse_control(hand_landmarks, frame.shape)
                elif self.drawing_mode:
                    frame = self.handle_drawing(hand_landmarks, frame)
                
                # Get hand information
                hand_label = hand_info.classification[0].label
                gesture = self.detect_gesture(hand_landmarks)
                distance = self.calculate_hand_distance(hand_landmarks)
                
                # Display hand information
                y_position = 30 + (idx * 60)
                text = f"{hand_label} Hand - Gesture: {gesture}"
                distance_text = f"Distance: {distance}cm"
                
                # Background rectangles
                for i, txt in enumerate([text, distance_text]):
                    (text_width, text_height), _ = cv2.getTextSize(
                        txt,
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        2
                    )
                    if margin_x >= 0 and y_position + (i*30) - 25 >= 0 and margin_x + text_width < frame.shape[1] and y_position + (i*30) + 10 < frame.shape[0]:
                        cv2.rectangle(
                            frame,
                            (margin_x, y_position + (i*30) - 25),
                            (margin_x + text_width, y_position + (i*30) + 10),
                            self.colors['background_color'],
                            -1
                        )
                        
                        # Draw text
                        cv2.putText(
                            frame,
                            txt,
                            (margin_x, y_position + (i*30)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1,
                            self.colors['text_color'],
                            2
                        )
        
        # Add recording indicator
        if self.recording:
            # Calculate recording duration
            duration = int(time.time() - self.recording_start_time)
            rec_text = f"REC {duration}s"
            cv2.putText(
                frame,
                rec_text,
                (frame.shape[1]-120, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 0, 255),
                2
            )
            
            # Add recording circle
            cv2.circle(
                frame,
                (frame.shape[1]-140, 63),
                10,
                (0, 0, 255),
                -1
            )
        
        # Add mouse control status
        if self.mouse_mode and self.prev_x is not None:
            status_text = f"Mouse: ({self.prev_x}, {self.prev_y})"
            if self.mouse_precision_mode:
                status_text += " [PRECISE]"
            
            cv2.putText(
                frame,
                status_text,
                (frame.shape[1]-250, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 165, 0),
                2
            )
        
        # If in voice mode, show voice assistant status
        if self.voice_mode:
            status = "Voice Assistant: Active" if self.voice_assistant.is_listening else "Voice Assistant: Inactive"
            cv2.putText(
                frame,
                status,
                (margin_x, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0) if self.voice_assistant.is_listening else (0, 0, 255),
                2
            )
        
        # Update controls list
        controls = [
            "Essential Controls:",
            "k: Gesture keyboard",
            "n: Voice assistant",
            "v: Volume control",
            "m: Mouse mode",
            "d: Drawing mode",
            "c: Counting mode",
            "q: Quit"
        ]
        
        # Add active mode indicator
        active_mode = None
        if self.keyboard_mode:
            active_mode = "Gesture Keyboard Mode"
        elif self.voice_mode:
            active_mode = "Voice Assistant Mode"
        elif self.mouse_mode:
            active_mode = f"Mouse Control {'(Precision)' if self.mouse_precision_mode else ''}"
        elif self.drawing_mode:
            active_mode = "Drawing Mode"
        elif self.volume_mode:
            active_mode = "Volume Control"
        elif self.counting_mode:
            active_mode = "Counting Mode"
            
        if active_mode:
            controls.insert(1, f"Active: {active_mode}")
        
        # Display controls in a more compact way
        for i, text in enumerate(controls):
            y_pos = frame.shape[0] - 160 + (i * 25)  # Reduced spacing
            if text:
                (text_width, text_height), _ = cv2.getTextSize(
                    text,
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    2
                )
                if margin_x >= 0 and y_pos - 20 >= 0 and margin_x + text_width < frame.shape[1] and y_pos + 10 < frame.shape[0]:
                    cv2.rectangle(
                        frame,
                        (margin_x, y_pos - 20),
                        (margin_x + text_width, y_pos + 10),
                        self.colors['background_color'],
                        -1
                    )
                    
                    # Choose text color
                    if "Active:" in text:
                        if "Mouse" in text:
                            text_color = (255, 165, 0)  # Orange
                        elif "Drawing" in text:
                            text_color = (0, 255, 255)  # Yellow
                        elif "Volume" in text:
                            text_color = self.colors['volume_color']
                        else:
                            text_color = (0, 255, 0)  # Green
                    else:
                        text_color = (255, 255, 255)
                    
                    cv2.putText(
                        frame,
                        text,
                        (margin_x, y_pos),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        text_color,
                        2
                    )
        
        # Resize frame if scale is not 1.0
        return self.resize_frame(frame)

    def take_screenshot(self, frame):
        """Save a screenshot"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(self.output_dir, f"screenshot_{timestamp}.jpg")
        cv2.imwrite(filename, frame)
        print(f"Screenshot saved: {filename}")

    def toggle_recording(self, frame):
        """Toggle video recording"""
        if not self.recording:
            # Start recording
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.output_dir, f"recording_{timestamp}.avi")
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            self.out = cv2.VideoWriter(filename, fourcc, 20.0, (frame.shape[1], frame.shape[0]))
            self.recording_start_time = time.time()
            self.recording = True
            print(f"Started recording: {filename}")
        else:
            # Stop recording
            self.out.release()
            self.recording = False
            print("Recording stopped")

def main():
    # Initialize detector
    detector = HandGestureDetector()
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    
    # Set initial capture resolution to HD if available
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame = cv2.flip(frame, 1)
        processed_frame = detector.process_frame(frame)
        
        # Check for voice commands
        if detector.voice_mode:
            try:
                while not detector.voice_assistant.command_queue.empty():
                    cmd = detector.voice_assistant.command_queue.get_nowait()
                    key = ord(cmd)
                    # Process the command as if it were a key press
                    if key == ord('k'):
                        detector.keyboard_mode = not detector.keyboard_mode
                        if detector.keyboard_mode:
                            detector.voice_mode = False
                            detector.counting_mode = False
                            detector.volume_mode = False
                            detector.mouse_mode = False
                            detector.drawing_mode = False
                        else:
                            detector.virtual_keyboard.clear_text()
                    elif key == ord('n'):
                        detector.voice_mode = not detector.voice_mode
                        if detector.voice_mode:
                            detector.voice_assistant.start_listening()
                            detector.keyboard_mode = False
                            detector.counting_mode = False
                            detector.volume_mode = False
                            detector.mouse_mode = False
                            detector.drawing_mode = False
                        else:
                            detector.voice_assistant.stop_listening()
                    elif key == ord('v'):
                        detector.volume_mode = not detector.volume_mode
                        if detector.volume_mode:
                            detector.keyboard_mode = False
                            detector.voice_mode = False
                            detector.counting_mode = False
                            detector.mouse_mode = False
                            detector.drawing_mode = False
                    elif key == ord('c'):
                        detector.counting_mode = not detector.counting_mode
                        detector.volume_mode = False
                        detector.mouse_mode = False
                        detector.drawing_mode = False
                        detector.keyboard_mode = False
                    elif key == ord('m'):
                        detector.mouse_mode = not detector.mouse_mode
                        detector.counting_mode = False
                        detector.volume_mode = False
                        detector.drawing_mode = False
                        detector.keyboard_mode = False
                    elif key == ord('d'):
                        detector.drawing_mode = not detector.drawing_mode
                        detector.counting_mode = False
                        detector.volume_mode = False
                        detector.mouse_mode = False
                        detector.keyboard_mode = False
                    elif key == ord('x'):
                        detector.clear_drawing()
                    elif key == ord('w'):
                        detector.save_drawing()
                    elif key == ord('s'):
                        detector.take_screenshot(processed_frame)
                    elif key == ord('f'):
                        detector.show_fps = not detector.show_fps
                    elif key == ord('+') or key == ord('='):  # Both + and = keys work
                        detector.increase_window_size()
                    elif key == ord('-') or key == ord('_'):  # Both - and _ keys work
                        detector.decrease_window_size()
            except queue.Empty:
                pass
        
        # Save frame if recording
        if detector.recording:
            detector.out.write(processed_frame)
        
        # Create named window with normal flags
        cv2.namedWindow('Hand Gesture Detection', cv2.WINDOW_NORMAL)
        cv2.imshow('Hand Gesture Detection', processed_frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('k'):
            detector.keyboard_mode = not detector.keyboard_mode
            if detector.keyboard_mode:
                detector.voice_mode = False
                detector.counting_mode = False
                detector.volume_mode = False
                detector.mouse_mode = False
                detector.drawing_mode = False
            else:
                detector.virtual_keyboard.clear_text()
        elif key == ord('n'):  # Changed to voice assistant toggle
            detector.voice_mode = not detector.voice_mode
            if detector.voice_mode:
                detector.voice_assistant.start_listening()
                detector.keyboard_mode = False
                detector.counting_mode = False
                detector.volume_mode = False
                detector.mouse_mode = False
                detector.drawing_mode = False
            else:
                detector.voice_assistant.stop_listening()
        elif key == ord('v'):
            detector.volume_mode = not detector.volume_mode
            if detector.volume_mode:
                detector.keyboard_mode = False
                detector.voice_mode = False
                detector.counting_mode = False
                detector.mouse_mode = False
                detector.drawing_mode = False
        elif key == ord('c'):
            detector.counting_mode = not detector.counting_mode
            detector.volume_mode = False
            detector.mouse_mode = False
            detector.drawing_mode = False
            detector.keyboard_mode = False
        elif key == ord('m'):
            detector.mouse_mode = not detector.mouse_mode
            detector.counting_mode = False
            detector.volume_mode = False
            detector.drawing_mode = False
            detector.keyboard_mode = False
        elif key == ord('d'):
            detector.drawing_mode = not detector.drawing_mode
            detector.counting_mode = False
            detector.volume_mode = False
            detector.mouse_mode = False
            detector.keyboard_mode = False
        elif key == ord('x'):
            detector.clear_drawing()
        elif key == ord('w'):
            detector.save_drawing()
        elif key == ord('s'):
            detector.take_screenshot(processed_frame)
        elif key == ord('f'):
            detector.show_fps = not detector.show_fps
        elif key == ord('+') or key == ord('='):  # Both + and = keys work
            detector.increase_window_size()
        elif key == ord('-') or key == ord('_'):  # Both - and _ keys work
            detector.decrease_window_size()
    
    # Cleanup
    if detector.recording:
        detector.out.release()
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main() 