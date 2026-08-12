# BrailleVision Backend 👁️⚙️

FastAPI-powered computer vision backend for Braille detection, classification, and text-to-speech synthesis.

## 🛠️ Architecture

- **`main.py`**: FastAPI entry point, CORS configuration, and REST route handlers.
- **`modules/preprocessor.py`**: Document ROI extraction, CLAHE contrast balancing, adaptive thresholding, and morphological cleanup.
- **`modules/detector.py`**: Contour analysis, circularity/fill/aspect ratio filtering, dot size & spacing calibration, and spatial lattice filtering.
- **`modules/recognizer.py`**: Cell segmentation, 6-dot grid mapping, character lookup (alphanumeric & punctuation), and bounding-box aggregation.
- **`modules/tts.py`**: Dual-mode speech synthesis supporting `pyttsx3` (offline) and `gTTS` (online).
- **`modules/ai_detector.py`**: Adapter interface for future YOLO/CNN deep learning model integration.
- **`test_pipeline.py`**: End-to-end verification script for test images.

## 🚀 Setup & Execution

### 1. Create Virtual Environment & Install Dependencies
```bash
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Key settings:
- `FRONTEND_URL`: `http://localhost:3000`
- `DEBUG`: `True`
- `TTS_MODE`: `offline` (use `online` on cloud servers lacking soundcards)
- `DATASET_DIR`: `./dataset`

### 3. Run the Server
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

## 📡 API Endpoints

- `GET /health` - Health check
- `POST /analyze` - Full analysis pipeline (returns text, metrics, cells, audio base64, debug visualizations)
- `POST /analyze-frame` - Lightweight frame analysis for real-time live scanning (no audio synthesis)
- `POST /speak` - Synthesize audio from text
- `POST /dataset/save` - Save captured frame + annotations to dataset folder
- `GET /dataset/export-yolo` - Export saved samples into YOLO label files
