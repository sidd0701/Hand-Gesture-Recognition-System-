import cv2
import numpy as np
import time
import speech_recognition as sr
from typing import List, Tuple, Dict
import threading
import queue

class VoiceKeyboard:
    def __init__(self):
        # Keyboard layouts - same as gesture keyboard
        self.layouts = {
            'default': [
                ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
                ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
                ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';'],
                ['Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '?'],
                ['Space', 'Backspace', 'Clear']
            ],
            'symbols': [
                ['!', '@', '#', '$', '%', '^', '&', '*', '(', ')'],
                ['-', '+', '=', '[', ']', '{', '}', '/', '\\', '|'],
                [':', '"', '\'', '<', '>', '~', '`', '?', '!', '.'],
                ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
                ['Space', 'Backspace', 'Clear']
            ]
        }
        
        # Keyboard settings
        self.key_size = 60
        self.key_margin = 8
        self.keyboard_x = None
        self.keyboard_y = None
        self.current_layout = 'default'
        
        # Text field settings
        self.text_field_height = 100
        self.text_field_margin = 20
        
        # State variables
        self.current_text = ""
        self.suggestions = []
        self.shift_active = False
        self.listening = False
        self.highlighted_key = None
        
        # Voice recognition setup
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.voice_command_queue = queue.Queue()
        
        # Visual feedback colors
        self.colors = {
            'key_normal': (60, 60, 60),
            'key_hover': (100, 150, 255),
            'key_special': (80, 80, 100),
            'text': (255, 255, 255),
            'suggestion_bg': (80, 80, 100),
            'text_bg': (40, 40, 40),
            'key_border': (180, 180, 180),
            'hover_border': (255, 255, 255),
            'listening_indicator': (0, 255, 0)
        }
        
        # Common words for suggestions
        self.common_words = [
            "the", "be", "to", "of", "and", "a", "in", "that", "have", "I",
            "it", "for", "not", "on", "with", "he", "as", "you", "do", "at",
            "this", "but", "his", "by", "from", "they", "we", "say", "her", "she"
        ]
        
        # Voice commands mapping
        self.voice_commands = {
            "space": "Space",
            "backspace": "Backspace",
            "clear": "Clear",
            "delete": "Backspace",
            "erase": "Backspace"
        }
        
        # Start voice recognition thread
        self.voice_thread = threading.Thread(target=self._voice_recognition_loop, daemon=True)
        self.voice_thread.start()

    def _voice_recognition_loop(self):
        """Background thread for continuous voice recognition"""
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
            
        while True:
            if self.listening:
                try:
                    with self.microphone as source:
                        audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=2)
                    try:
                        text = self.recognizer.recognize_google(audio).lower()
                        self.voice_command_queue.put(text)
                    except sr.UnknownValueError:
                        pass
                    except sr.RequestError:
                        print("Could not request results from speech recognition service")
                except (sr.WaitTimeoutError, Exception) as e:
                    pass
            else:
                time.sleep(0.1)

    def process_voice_command(self):
        """Process any pending voice commands"""
        try:
            while not self.voice_command_queue.empty():
                command = self.voice_command_queue.get_nowait()
                
                # Handle special commands
                if command in self.voice_commands:
                    self.press_key(self.voice_commands[command])
                # Handle letter-by-letter dictation
                elif len(command) == 1 and command.isalnum():
                    self.press_key(command.upper())
                # Handle word dictation
                else:
                    self.current_text += " " + command if self.current_text else command
                    self.update_suggestions()
        except queue.Empty:
            pass

    def draw_keyboard(self, frame: np.ndarray) -> np.ndarray:
        h, w, _ = frame.shape
        
        # Calculate keyboard dimensions
        total_width = (10 * (self.key_size + self.key_margin)) + self.key_margin
        total_height = (5 * (self.key_size + self.key_margin)) + self.key_margin
        
        # Center keyboard
        if self.keyboard_x is None:
            self.keyboard_x = int(w - total_width - 100)
        if self.keyboard_y is None:
            self.keyboard_y = int((h // 2) - (total_height // 2) + 30)
        
        # Draw text field
        self.draw_text_field(frame, w)
        
        # Draw keyboard background
        overlay = frame.copy()
        x1 = int(self.keyboard_x - self.key_margin - 15)
        y1 = int(self.keyboard_y - self.text_field_height - self.text_field_margin - 55)
        x2 = int(self.keyboard_x + total_width + 15)
        y2 = int(self.keyboard_y + total_height + 15)
        
        if x1 >= 0 and y1 >= 0 and x2 < w and y2 < h:
            cv2.rectangle(overlay, (x1, y1), (x2, y2), (20, 20, 20), -1)
            cv2.addWeighted(overlay, 0.9, frame, 0.1, 0, frame)
        
        # Draw keyboard
        layout = self.layouts[self.current_layout]
        y = int(self.keyboard_y)
        for row in layout:
            x = int(self.keyboard_x)
            for key in row:
                width = int(self.get_key_width(key))
                height = int(self.key_size)
                
                if x >= 0 and y >= 0 and x + width < w and y + height < h:
                    # Determine key color
                    is_highlighted = key == self.highlighted_key
                    color = (self.colors['key_hover'] if is_highlighted else
                            self.colors['key_special'] if key in ['Space', 'Backspace', 'Clear']
                            else self.colors['key_normal'])
                    border_color = self.colors['hover_border'] if is_highlighted else self.colors['key_border']
                    
                    # Draw key
                    cv2.rectangle(frame, (x, y), (x + width, y + height), color, -1)
                    cv2.rectangle(frame, (x, y), (x + width, y + height), border_color, 2)
                    
                    # Draw key label
                    display_key = self.get_display_key(key)
                    text_size = cv2.getTextSize(display_key, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
                    text_x = int(x + (width - text_size[0]) // 2)
                    text_y = int(y + (height + text_size[1]) // 2)
                    
                    cv2.putText(frame, display_key, (text_x + 1, text_y + 1),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 3)
                    cv2.putText(frame, display_key, (text_x, text_y),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.colors['text'], 2)
                
                x += width + self.key_margin
            y += height + self.key_margin
        
        # Draw word suggestions
        self.draw_suggestions(frame)
        
        # Draw listening indicator
        if self.listening:
            cv2.circle(frame, 
                      (self.keyboard_x + total_width - 20, self.keyboard_y - self.text_field_height - 20),
                      10, self.colors['listening_indicator'], -1)
        
        # Process voice commands
        self.process_voice_command()
        
        return frame

    def get_key_width(self, key: str) -> int:
        """Get width of a key based on its type"""
        if key == 'Space':
            return self.key_size * 5
        elif key in ['Backspace', 'Clear']:
            return self.key_size * 2.5
        return self.key_size

    def get_display_key(self, key: str) -> str:
        """Get the display text for a key"""
        if key == 'Space':
            return '␣'
        elif key == 'Backspace':
            return '←'
        return key

    def press_key(self, key: str) -> None:
        """Handle key press"""
        self.highlighted_key = key
        
        if key == 'Backspace':
            self.current_text = self.current_text[:-1]
        elif key == 'Space':
            self.current_text += ' '
        elif key == 'Clear':
            self.clear_text()
        else:
            if self.shift_active:
                self.current_text += key.upper()
                self.shift_active = False
            else:
                self.current_text += key.lower()
        
        self.update_suggestions()
        
        # Clear highlight after a short delay
        threading.Timer(0.2, self.clear_highlight).start()

    def clear_highlight(self):
        """Clear the highlighted key"""
        self.highlighted_key = None

    def draw_text_field(self, frame: np.ndarray, frame_width: int) -> None:
        """Draw text input field"""
        text_field_y = self.keyboard_y - self.text_field_height - self.text_field_margin
        
        cv2.rectangle(frame, 
                     (self.keyboard_x - self.key_margin - 10, text_field_y - 10),
                     (self.keyboard_x + (10 * (self.key_size + self.key_margin)) + 10, 
                      text_field_y + self.text_field_height + 10),
                     (30, 30, 30), -1)
        cv2.rectangle(frame,
                     (self.keyboard_x - self.key_margin - 10, text_field_y - 10),
                     (self.keyboard_x + (10 * (self.key_size + self.key_margin)) + 10, 
                      text_field_y + self.text_field_height + 10),
                     self.colors['key_border'], 2)
        
        cursor = "│" if time.time() % 1 > 0.5 else " "
        text_to_display = self.current_text + cursor
        
        lines = text_to_display.split('\n')
        for i, line in enumerate(lines[:2]):
            cv2.putText(frame, line,
                       (self.keyboard_x + 6, text_field_y + 45 + i*35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 3)
            cv2.putText(frame, line,
                       (self.keyboard_x + 5, text_field_y + 45 + i*35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

    def draw_suggestions(self, frame: np.ndarray) -> None:
        """Draw word suggestions"""
        if self.suggestions:
            y = self.keyboard_y - self.text_field_height - self.text_field_margin - 45
            x = self.keyboard_x
            for suggestion in self.suggestions[:5]:
                cv2.rectangle(frame, (x, y), (x + 120, y + 35),
                            self.colors['suggestion_bg'], -1)
                cv2.rectangle(frame, (x, y), (x + 120, y + 35),
                            self.colors['key_border'], 2)
                
                cv2.putText(frame, suggestion, (x + 6, y + 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 3)
                cv2.putText(frame, suggestion, (x + 5, y + 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                x += 125

    def update_suggestions(self) -> None:
        """Update word suggestions"""
        words = self.current_text.split()
        if words:
            current_word = words[-1].lower()
            if current_word:
                self.suggestions = [
                    word for word in self.common_words
                    if word.lower().startswith(current_word)
                ][:5]
            else:
                self.suggestions = []
        else:
            self.suggestions = []

    def toggle_listening(self) -> None:
        """Toggle voice recognition on/off"""
        self.listening = not self.listening

    def clear_text(self) -> None:
        """Clear current text"""
        self.current_text = ""
        self.suggestions = []
        self.shift_active = False

    def get_text(self) -> str:
        """Get current text"""
        return self.current_text 