import os
import sys
import cv2
import numpy as np

from modules.preprocessor import decode_image, preprocess_for_detection, save_debug_image
from modules.detector import detect_braille_dots, draw_detections
from modules.recognizer import recognize
from modules.tts import speak

def run_test(image_path: str):
    print(f"--- Starting Pipeline Test on {image_path} ---")
    
    # 1. Load image
    with open(image_path, "rb") as f:
        image_bytes = f.read()
    print("1. Read image bytes successfully.")
    
    # 2. Preprocess
    original_img = decode_image(image_bytes)
    stages = preprocess_for_detection(original_img)
    binary_img = stages["threshold"]
    print("2. Preprocessing complete.")
    save_debug_image(binary_img, "test_preprocessed.jpg")
    
    # 3. Detect
    detection = detect_braille_dots(binary_img, stages["roi_box"])
    filtered_dots = detection["dots"]
    print(f"3. Detection complete. Kept {len(filtered_dots)} dots.")
    print(f"   Rejected {detection['rejected_count']} candidates.")
    
    annotated_img = draw_detections(original_img, filtered_dots, roi_box=stages["roi_box"])
    save_debug_image(annotated_img, "test_annotated.jpg")
    
    # 4. Recognize
    text = recognize(filtered_dots)
    print(f"4. Recognition complete. Output Text: '{text}'")
    
    assert text.strip() != "", "Error: Recognition output is empty!"
    
    # 5. TTS
    audio_bytes, mime = speak(text, prefer_offline=True)
    print(f"5. TTS generation complete. Output: {len(audio_bytes)} bytes ({mime}).")
    
    print("--- Pipeline Test Passed! ---")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_pipeline.py <path_to_image>")
        sys.exit(1)
        
    try:
        run_test(sys.argv[1])
    except Exception as e:
        print(f"Test failed with error: {e}")
