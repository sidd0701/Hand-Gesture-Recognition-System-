import cv2
import numpy as np
from typing import List, Tuple, Dict
import time

class VirtualKeyboard:
    def __init__(self):
        # Keyboard layouts - simplified layout with most common keys
        self.layouts = {
            'default': [
                ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
                ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
                ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';'],
                ['Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '?'],
                ['Space', 'Backspace', 'Clear']  # Simplified bottom row
            ],
            'symbols': [
                ['!', '@', '#', '$', '%', '^', '&', '*', '(', ')'],
                ['-', '+', '=', '[', ']', '{', '}', '/', '\\', '|'],
                [':', '"', '\'', '<', '>', '~', '`', '?', '!', '.'],
                ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
                ['Space', 'Backspace', 'Clear']
            ]
        }
        
        # Keyboard settings - increased sizes for better usability
        self.key_size = 60  # Increased from 45
        self.key_margin = 8  # Increased from 4
        self.keyboard_x = None
        self.keyboard_y = None
        self.hover_time = 1.0  # Slightly reduced for better responsiveness
        self.current_layout = 'default'
        
        # Text field settings
        self.text_field_height = 100  # Increased from 80
        self.text_field_margin = 20  # Increased from 15
        
        # State variables
        self.current_text = ""
        self.hover_start = None
        self.hover_key = None
        self.suggestions = []
        self.shift_active = False
        self.last_key_press = 0
        self.key_cooldown = 0.5  # Slightly reduced for better responsiveness
        self.last_pressed_keys = set()
        
        # Visual feedback - enhanced colors for better visibility
        self.colors = {
            'key_normal': (60, 60, 60),  # Lighter base color
            'key_hover': (100, 150, 255),  # More visible hover color
            'key_special': (80, 80, 100),  # More distinct special keys
            'text': (255, 255, 255),
            'suggestion_bg': (80, 80, 100),
            'active_hand': (0, 255, 0),
            'text_bg': (40, 40, 40),  # Lighter text background
            'key_border': (180, 180, 180),  # Brighter borders
            'hover_border': (255, 255, 255)  # White border for hovered keys
        }
        
        # Common words for suggestions
        self.common_words = [
            "the", "be", "to", "of", "and", "a", "in", "that", "have", "I",
            "it", "for", "not", "on", "with", "he", "as", "you", "do", "at",
            "this", "but", "his", "by", "from", "they", "we", "say", "her", "she"
        ]

    def draw_keyboard(self, frame: np.ndarray, finger_positions: List[Tuple[int, int]] = None) -> np.ndarray:
        h, w, _ = frame.shape
        
        # Calculate keyboard dimensions
        total_width = (10 * (self.key_size + self.key_margin)) + self.key_margin
        total_height = (5 * (self.key_size + self.key_margin)) + self.key_margin
        
        # Center keyboard more and ensure coordinates are integers
        if self.keyboard_x is None:
            self.keyboard_x = int(w - total_width - 100)  # Convert to int
        if self.keyboard_y is None:
            self.keyboard_y = int((h // 2) - (total_height // 2) + 30)  # Convert to int
        
        # Draw text field
        self.draw_text_field(frame, w)
        
        # Draw keyboard background with enhanced visibility
        overlay = frame.copy()
        # Larger padding around keyboard - ensure all coordinates are integers
        x1 = int(self.keyboard_x - self.key_margin - 15)
        y1 = int(self.keyboard_y - self.text_field_height - self.text_field_margin - 55)
        x2 = int(self.keyboard_x + total_width + 15)
        y2 = int(self.keyboard_y + total_height + 15)
        
        # Validate coordinates
        if x1 >= 0 and y1 >= 0 and x2 < w and y2 < h:
            cv2.rectangle(overlay, (x1, y1), (x2, y2), (20, 20, 20), -1)
            cv2.addWeighted(overlay, 0.9, frame, 0.1, 0, frame)
        
        # Process hovering keys
        hovering_keys = set()
        if finger_positions:
            for fx, fy in finger_positions:
                key_info = self.get_key_at_position(fx, fy)
                if key_info:
                    hovering_keys.add(key_info['key'])
        
        # Draw keyboard with enhanced visual feedback
        layout = self.layouts[self.current_layout]
        y = int(self.keyboard_y)  # Convert to int
        for row in layout:
            x = int(self.keyboard_x)  # Convert to int
            for key in row:
                width = int(self.get_key_width(key))  # Convert to int
                height = int(self.key_size)  # Convert to int
                
                # Validate coordinates
                if x >= 0 and y >= 0 and x + width < w and y + height < h:
                    is_hovering = key in hovering_keys
                    color = (self.colors['key_hover'] if is_hovering else
                            self.colors['key_special'] if key in ['Space', 'Backspace', 'Clear']
                            else self.colors['key_normal'])
                    border_color = self.colors['hover_border'] if is_hovering else self.colors['key_border']
                    
                    # Draw key with enhanced visual style
                    cv2.rectangle(frame, (x, y), (x + width, y + height), color, -1)
                    cv2.rectangle(frame, (x, y), (x + width, y + height), border_color, 2)
                    
                    # Draw key label with better visibility
                    display_key = self.get_display_key(key)
                    text_size = cv2.getTextSize(display_key, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
                    text_x = int(x + (width - text_size[0]) // 2)
                    text_y = int(y + (height + text_size[1]) // 2)
                    
                    # Add shadow effect for better readability
                    cv2.putText(frame, display_key, (text_x + 1, text_y + 1),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 3)
                    cv2.putText(frame, display_key, (text_x, text_y),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.colors['text'], 2)
                
                x += width + self.key_margin
            y += height + self.key_margin
        
        # Draw word suggestions with better visibility
        self.draw_suggestions(frame)
        
        # Handle key presses
        current_time = time.time()
        for key in hovering_keys:
            if key not in self.last_pressed_keys:
                if current_time - self.last_key_press >= self.key_cooldown:
                    self.press_key(key)
                    self.last_pressed_keys.add(key)
                    self.last_key_press = current_time
        
        self.last_pressed_keys -= hovering_keys
        return frame

    def get_key_width(self, key: str) -> int:
        """Get width of a key based on its type"""
        if key == 'Space':
            return self.key_size * 5  # Wider space bar
        elif key in ['Backspace', 'Clear']:
            return self.key_size * 2.5  # Wider function keys
        return self.key_size

    def get_display_key(self, key: str) -> str:
        """Get the display text for a key"""
        if key == 'Space':
            return '␣'
        elif key == 'Backspace':
            return '←'
        elif key == 'Enter':
            return '↵'
        return key

    def get_key_at_position(self, x: int, y: int) -> Dict:
        """Get key information at given position"""
        layout = self.layouts[self.current_layout]
        current_y = self.keyboard_y
        
        for row_idx, row in enumerate(layout):
            current_x = self.keyboard_x
            for key in row:
                width = self.get_key_width(key)
                height = self.key_size
                
                if (current_x <= x <= current_x + width and 
                    current_y <= y <= current_y + height):
                    return {
                        'key': key,
                        'row': row_idx,
                        'x': current_x,
                        'y': current_y,
                        'width': width,
                        'height': height
                    }
                
                current_x += width + self.key_margin
            current_y += height + self.key_margin
        
        return None

    def press_key(self, key: str) -> None:
        """Handle key press"""
        if key == 'Backspace':
            self.current_text = self.current_text[:-1]
        elif key == 'Space':
            self.current_text += ' '
        elif key == 'Enter':
            self.current_text += '\n'
        elif key == 'Shift':
            self.shift_active = not self.shift_active
        elif key == 'Clear':
            self.clear_text()
        elif key == 'ABC':
            self.current_layout = 'default' if self.current_layout == 'symbols' else 'symbols'
        else:
            if self.shift_active:
                self.current_text += key.upper()
                self.shift_active = False
            else:
                self.current_text += key.lower()
        
        # Update suggestions
        self.update_suggestions()

    def draw_text_field(self, frame: np.ndarray, frame_width: int) -> None:
        """Draw text input field with enhanced visibility"""
        text_field_y = self.keyboard_y - self.text_field_height - self.text_field_margin
        
        # Draw text field background with better contrast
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
        
        # Draw current text with enhanced visibility
        cursor = "│" if time.time() % 1 > 0.5 else " "  # Better cursor visibility
        text_to_display = self.current_text + cursor
        
        # Handle multi-line text with improved spacing
        lines = text_to_display.split('\n')
        for i, line in enumerate(lines[:2]):
            # Add text shadow for better readability
            cv2.putText(frame, line,
                       (self.keyboard_x + 6, text_field_y + 45 + i*35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 3)
            cv2.putText(frame, line,
                       (self.keyboard_x + 5, text_field_y + 45 + i*35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

    def draw_suggestions(self, frame: np.ndarray) -> None:
        """Draw word suggestions with enhanced visibility"""
        if self.suggestions:
            y = self.keyboard_y - self.text_field_height - self.text_field_margin - 45
            x = self.keyboard_x
            for suggestion in self.suggestions[:5]:
                # Draw suggestion box with better contrast
                cv2.rectangle(frame, (x, y), (x + 120, y + 35),
                            self.colors['suggestion_bg'], -1)
                cv2.rectangle(frame, (x, y), (x + 120, y + 35),
                            self.colors['key_border'], 2)
                
                # Add text shadow for better readability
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
                # Get word suggestions
                self.suggestions = [
                    word for word in self.common_words
                    if word.lower().startswith(current_word)
                ][:5]
            else:
                self.suggestions = []
        else:
            self.suggestions = []

    def get_text(self) -> str:
        """Get current text"""
        return self.current_text

    def clear_text(self) -> None:
        """Clear current text"""
        self.current_text = ""
        self.suggestions = []
        self.shift_active = False 