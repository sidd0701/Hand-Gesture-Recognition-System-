from hand_gesture_detection import HandGestureDetector
import cv2

def main():
    # Initialize the detector
    detector = HandGestureDetector()
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    
    print("Starting hand gesture detection...")
    print("Press 'q' to quit")
    
    while True:
        # Read frame from webcam
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break
            
        # Process frame
        frame = cv2.flip(frame, 1)
        processed_frame = detector.process_frame(frame)
        
        # Display the frame
        cv2.imshow('Hand Gesture Detection Test', processed_frame)
        
        # Break loop on 'q' press
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main() 