import os
import base64
import time
import json
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import io
import cv2
from dotenv import load_dotenv

from modules.tts import speak
from modules.preprocessor import decode_image, preprocess_for_detection
from modules.detector import detect_braille_dots, draw_detections
from modules.recognizer import recognize_with_cells

load_dotenv()

app = FastAPI(title="BrailleVision API")

# Setup CORS securely using environment variables
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")

# In production, strictly allow only the specified frontend domain
allowed_origins = [FRONTEND_URL]
if DEBUG:
    allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SpeakRequest(BaseModel):
    text: str
    offline: bool = True

class AnalyzeRequest(BaseModel):
    image: str
    include_audio: bool = True
    debug: bool = False
    debug_stage: str = "translated"

class DatasetSampleRequest(BaseModel):
    image: str
    dots: list[dict] = []
    cells: list[dict] = []
    text: str = ""
    notes: str = ""
    corrected: bool = False

@app.get("/health")
async def health_check():
    return {"status": "ok"}

def _decode_request_image(image: str) -> bytes:
    b64_data = image.split(",")[-1] if "," in image else image
    return base64.b64decode(b64_data)

def _image_to_base64(img) -> str:
    if len(img.shape) == 2:
        encoded_img = img
    else:
        encoded_img = img
    ok, buffer = cv2.imencode(".jpg", encoded_img)
    return base64.b64encode(buffer).decode("utf-8") if ok else ""

def _debug_image(stage: str, original_img, stages: dict, dots: list[dict], cells: list[dict], roi_box: dict) -> str:
    if stage == "raw_threshold":
        return _image_to_base64(stages["threshold"])
    if stage == "filtered_dots":
        return _image_to_base64(draw_detections(original_img, dots, [], roi_box))
    if stage == "grouped_cells":
        return _image_to_base64(draw_detections(original_img, dots, cells, roi_box))
    if stage == "contours":
        contour_img = cv2.cvtColor(stages["threshold"], cv2.COLOR_GRAY2BGR)
        contours, _ = cv2.findContours(stages["threshold"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(contour_img, contours, -1, (0, 255, 255), 1)
        return _image_to_base64(contour_img)
    return _image_to_base64(draw_detections(original_img, dots, cells, roi_box))

@app.post("/analyze")
async def analyze_braille(req: AnalyzeRequest):
    """
    Analyzes base64 image and returns recognized Braille text + audio.
    """
    try:
        started = time.perf_counter()

        image_bytes = _decode_request_image(req.image)

        original_img = decode_image(image_bytes)
        height, width = original_img.shape[:2]
        
        stages = preprocess_for_detection(original_img)
        detection = detect_braille_dots(stages["threshold"], stages["roi_box"])
        filtered_dots = detection["dots"]
        recognition = recognize_with_cells(filtered_dots)
        text = recognition["text"]
        
        audio_base64 = ""
        audio_content_type = ""
        if req.include_audio and text:
            prefer_offline = os.getenv("TTS_MODE", "offline").lower() == "offline"
            audio_bytes, audio_content_type = speak(text, prefer_offline=prefer_offline)
            audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

        debug_image_base64 = ""
        if req.debug:
            debug_image_base64 = _debug_image(
                req.debug_stage,
                original_img,
                stages,
                filtered_dots,
                recognition["cells"],
                stages["roi_box"],
            )

        latency_ms = int((time.perf_counter() - started) * 1000)
        
        return {
            "text": text,
            "dots_detected": len(filtered_dots),
            "audio_base64": audio_base64,
            "audio_content_type": audio_content_type,
            "dots": filtered_dots,
            "cells": recognition["cells"],
            "confidence": recognition["confidence"],
            "geometry": recognition["geometry"],
            "roi": stages["roi_box"],
            "calibration": detection["calibration"],
            "candidate_count": detection["candidate_count"],
            "rejected_count": detection["rejected_count"],
            "false_positive_rate": detection["false_positive_rate"],
            "latency_ms": latency_ms,
            "image_width": width,
            "image_height": height,
            "words_translated": len(text.split()) if text else 0,
            "debug_image_base64": debug_image_base64,
        }
    except Exception as e:
        return {"error": str(e)}

@app.post("/analyze-frame")
async def analyze_frame(req: AnalyzeRequest):
    """
    Lightweight frame analysis for real-time scanning. Audio is disabled by default.
    """
    req.include_audio = False
    return await analyze_braille(req)

@app.post("/dataset/save")
async def save_dataset_sample(req: DatasetSampleRequest):
    """
    Saves a captured frame and current annotations for later review/correction.
    """
    dataset_dir = os.getenv("DATASET_DIR", os.path.join(os.getcwd(), "dataset"))
    images_dir = os.path.join(dataset_dir, "images")
    labels_dir = os.path.join(dataset_dir, "labels")
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(labels_dir, exist_ok=True)

    sample_id = datetime.utcnow().strftime("%Y%m%dT%H%M%S%f")
    image_bytes = _decode_request_image(req.image)
    image_path = os.path.join(images_dir, f"{sample_id}.jpg")
    label_path = os.path.join(labels_dir, f"{sample_id}.json")

    with open(image_path, "wb") as image_file:
        image_file.write(image_bytes)

    with open(label_path, "w", encoding="utf-8") as label_file:
        json.dump({
            "id": sample_id,
            "image": image_path,
            "dots": req.dots,
            "cells": req.cells,
            "text": req.text,
            "notes": req.notes,
            "corrected": req.corrected,
        }, label_file, indent=2)

    return {"id": sample_id, "image_path": image_path, "label_path": label_path}

@app.get("/dataset/export-yolo")
async def export_yolo_labels():
    """
    Exports dot annotations to YOLO text files. Class 0 is a Braille dot.
    """
    dataset_dir = os.getenv("DATASET_DIR", os.path.join(os.getcwd(), "dataset"))
    labels_dir = os.path.join(dataset_dir, "labels")
    yolo_dir = os.path.join(dataset_dir, "yolo_labels")
    os.makedirs(yolo_dir, exist_ok=True)

    exported = 0
    for name in os.listdir(labels_dir) if os.path.exists(labels_dir) else []:
        if not name.endswith(".json"):
            continue
        with open(os.path.join(labels_dir, name), "r", encoding="utf-8") as label_file:
            sample = json.load(label_file)
        img = cv2.imread(sample["image"])
        if img is None:
            continue
        height, width = img.shape[:2]
        lines = []
        for dot in sample.get("dots", []):
            radius = dot.get("radius", dot.get("size", 8) / 2)
            box_w = (radius * 2) / width
            box_h = (radius * 2) / height
            cx = dot["x"] / width
            cy = dot["y"] / height
            lines.append(f"0 {cx:.6f} {cy:.6f} {box_w:.6f} {box_h:.6f}")
        with open(os.path.join(yolo_dir, name.replace(".json", ".txt")), "w", encoding="utf-8") as yolo_file:
            yolo_file.write("\n".join(lines))
        exported += 1

    return {"exported": exported, "path": yolo_dir}

@app.post("/speak")
async def speak_text(req: SpeakRequest):
    """
    Endpoint for Text-to-Speech synthesis.
    """
    audio_bytes, content_type = speak(req.text, prefer_offline=req.offline)
    
    return StreamingResponse(
        io.BytesIO(audio_bytes),
        media_type=content_type
    )
