import cv2
import numpy as np
import os
import sys

def save_debug_image(img: np.ndarray, name: str):
    """
    Saves the given image to the /tmp/debug/ folder for inspection.
    """
    debug_dir = "/tmp/debug"
    os.makedirs(debug_dir, exist_ok=True)
    filepath = os.path.join(debug_dir, name)
    cv2.imwrite(filepath, img)
    print(f"Debug image saved to {filepath}")

def decode_image(image_bytes: bytes) -> np.ndarray:
    """
    Decodes raw image bytes into an OpenCV BGR image.
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image bytes")

    return img

def preprocess_image(img: np.ndarray) -> np.ndarray:
    """
    Preprocesses a BGR image to a binary image optimized for Braille dot detection.
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    normalized = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    illumination_corrected = clahe.apply(blurred)

    # Blend normalized and CLAHE output to retain embossed dot edges.
    enhanced = cv2.addWeighted(normalized, 0.35, illumination_corrected, 0.65, 0)

    binary = cv2.adaptiveThreshold(
        enhanced,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        21,
        5
    )

    open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, open_kernel, iterations=1)
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, close_kernel, iterations=1)

    return closed

def find_document_roi(img: np.ndarray) -> tuple[np.ndarray, dict]:
    """
    Finds the largest paper-like region and returns a cropped ROI plus offset metadata.
    Falls back to a centered crop to avoid processing faces/background edges.
    """
    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 45, 140)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8), iterations=1)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    min_area = width * height * 0.12
    best_rect = None
    best_area = 0

    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        aspect = w / max(h, 1)
        if 0.45 <= aspect <= 2.8 and area > best_area:
            best_rect = (x, y, w, h)
            best_area = area

    if best_rect is None:
        margin_x = int(width * 0.12)
        margin_y = int(height * 0.12)
        best_rect = (margin_x, margin_y, width - (margin_x * 2), height - (margin_y * 2))

    x, y, w, h = best_rect
    pad = int(max(width, height) * 0.02)
    x0 = max(0, x - pad)
    y0 = max(0, y - pad)
    x1 = min(width, x + w + pad)
    y1 = min(height, y + h + pad)

    return img[y0:y1, x0:x1], {
        "x": int(x0),
        "y": int(y0),
        "width": int(x1 - x0),
        "height": int(y1 - y0),
        "source": "document" if best_area else "center_fallback",
    }

def preprocess_for_detection(img: np.ndarray) -> dict:
    """
    Runs document ROI extraction and thresholding, returning debug-ready stages.
    """
    roi, roi_box = find_document_roi(img)
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    binary = preprocess_image(roi)

    return {
        "roi": roi,
        "roi_box": roi_box,
        "gray": gray,
        "threshold": binary,
    }

def preprocess(image_bytes: bytes) -> np.ndarray:
    """
    Preprocesses raw image bytes to a binary image optimized for Braille dot detection.
    """
    return preprocess_image(decode_image(image_bytes))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python preprocessor.py <path_to_image>")
        sys.exit(1)
        
    image_path = sys.argv[1]
    
    try:
        with open(image_path, "rb") as f:
            image_bytes = f.read()
            
        processed_image = preprocess(image_bytes)
        
        # Determine the output filename based on the input filename
        base_name = os.path.basename(image_path)
        debug_name = f"preprocessed_{base_name}"
        
        save_debug_image(processed_image, debug_name)
    except Exception as e:
        print(f"Error processing image: {e}")
