# BrailleVision 👁️➡️🔊

<div align="center">
  <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Eye.png" alt="Eye" width="90" />
  <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Loudspeaker.png" alt="Speaker" width="90" />
  
  <h3>Real-time Braille-to-Speech Translator powered by Computer Vision</h3>

  <p align="center">
    <img src="https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi" alt="FastAPI" />
    <img src="https://img.shields.io/badge/Next.js_16-black?style=for-the-badge&logo=next.js" alt="Next.js" />
    <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv" alt="OpenCV" />
    <img src="https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css" alt="Tailwind CSS" />
    <img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
    <img src="https://img.shields.io/badge/Python_3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11" />
  </p>
</div>

---

## 📖 Overview

**BrailleVision** is an assistive web application engineered to bridge the accessibility gap for the visually impaired. By pointing any standard smartphone or webcam at Grade-1 embossed Braille text, BrailleVision processes the video frame through a computer vision pipeline to isolate, detect, group, and translate Braille cells into English text and spoken audio.

---

## 🏗️ Architecture & Pipeline Flow

```mermaid
flowchart LR
    A[Camera Feed / Upload] --> B[Preprocessor]
    B --> C[Dot Detector]
    C --> D[Cell Recognizer]
    D --> E[TTS Audio Engine]
    D --> F[UI Display & Metrics]
    E --> G[Audio Playback]

    subgraph Preprocessing
    B1[Document ROI Detection] --> B2[CLAHE Contrast] --> B3[Adaptive Thresholding] --> B4[Morphological Ops]
    end

    subgraph Recognition
    C1[Circularity & Fill Filters] --> C2[Lattice Clustering] --> C3[6-Dot Cell Mapping] --> C4[English Text]
    end
```

---

## ✨ Key Features

- 📹 **Real-Time Camera & Live Scan Mode**: Directly hooks into the device's environment camera with automatic continuous scanning (~900ms cycle) or single-frame manual capture.
- 🧪 **Interactive Demo Mode**: Built-in simulator to test Braille recognition and audio feedback without needing a physical camera or Braille printout.
- 🔬 **5-Stage Debug Inspector**: Switchable live visual inspection stages:
  - `Raw threshold`
  - `Contours`
  - `Filtered dots`
  - `Grouped cells`
  - `Translated cells`
- 🎯 **Heuristic Computer Vision Engine**:
  - **Dynamic ROI Cropping**: Automatically identifies document boundaries and ignores background clutter.
  - **CLAHE Illumination Correction**: Normalizes shadows and highlights across varying lighting conditions.
  - **Adaptive Thresholding & Morphological Cleanup**: Robust extraction of embossed dots.
  - **Camera-Realistic Tolerances**: Dot circularity ($\ge 0.45$), aspect ratio ($0.55 - 1.8$), and fill ratios ($0.30 - 0.92$).
- 🔊 **Dual-Engine Text-to-Speech (TTS)**:
  - **Offline Mode**: Powered by `pyttsx3` for zero-latency local speech synthesis without network dependency.
  - **Online Mode**: Powered by `gTTS` (Google Translate Voice) for natural-sounding speech in cloud deployments.
- 📊 **Detailed Metrics & Diagnostics HUD**: Real-time display of FPS, latency (ms), confidence %, cell count, word count, rejected dot count, false-positive estimate, and dot radius/gap calibration.
- 📦 **Dataset Collector & YOLO Annotation Exporter**: Capture live frames, annotate/correct recognized text, and export labels directly to YOLO standard format for machine learning training.
- ♿ **High-Contrast Accessible UI**: Engineered with WCAG compliance, screen-reader friendly `aria-label` attributes, and clean typography.

---

## 📂 Project Structure

```text
braille/
├── backend/
│   ├── dataset/              # Captured dataset images & YOLO annotations
│   │   └── yolo_labels/      # Exported .txt label files
│   ├── modules/
│   │   ├── ai_detector.py    # YOLO/CNN model adapter interface
│   │   ├── detector.py       # Dot contour extraction, filtering & calibration
│   │   ├── preprocessor.py   # Document ROI, CLAHE, adaptive thresholding
│   │   ├── recognizer.py     # 6-dot grid clustering & Braille mapping
│   │   └── tts.py            # Dual-engine speech synthesis (pyttsx3 / gTTS)
│   ├── utils/
│   │   └── helpers.py        # Helper utilities
│   ├── .env.example          # Environment template
│   ├── main.py               # FastAPI application & REST endpoints
│   ├── requirements.txt      # Python dependencies
│   └── test_pipeline.py      # Automated pipeline verification script
├── frontend/
│   ├── app/
│   │   ├── globals.css       # Styling & design system tokens
│   │   ├── layout.tsx        # App root layout
│   │   └── page.tsx          # Main BrailleVision application page
│   ├── components/
│   │   ├── CameraFeed.tsx    # Live camera stream, HUD & debug overlay
│   │   ├── SpeechControls.tsx# Audio player, mute, & replay controls
│   │   └── TranslationPanel.tsx # Output display, metrics HUD & history
│   ├── lib/
│   │   └── api.ts            # Typed client API client for backend
│   ├── package.json          # Frontend dependencies & scripts
│   ├── tsconfig.json         # TypeScript configuration
│   └── vercel.json           # Vercel deployment configuration
├── render.yaml               # Render Cloud blueprint for backend deployment
└── README.md                 # Project documentation
```

---

## 🚀 Quick Start Guide

### Prerequisites
- **Python**: `3.10+` or `3.11`
- **Node.js**: `18.x` or `20.x` / `npm`

---

### 1. Backend Setup (FastAPI)

```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate       # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env

# Start the FastAPI server
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

> **API Docs**: Once started, open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) to explore the interactive Swagger documentation.

---

### 2. Frontend Setup (Next.js 16)

```bash
# Open a new terminal and navigate to frontend directory
cd frontend

# Install Node dependencies
npm install

# Start the development server
npm run dev
```

> Open [http://localhost:3000](http://localhost:3000) in your browser to use the application.

---

## ⚙️ Environment Configuration

### Backend (`backend/.env`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `FRONTEND_URL` | `http://localhost:3000` | Allowed CORS origin for the frontend client. |
| `DEBUG` | `True` | Enables CORS wildcard `*` and verbose debug logs. |
| `TTS_MODE` | `offline` | Choice of `offline` (`pyttsx3`) or `online` (`gTTS`). |
| `DATASET_DIR` | `./dataset` | Filesystem path for storing captured frames and labels. |

### Frontend (`frontend/lib/api.ts` or `.env.local`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `NEXT_PUBLIC_API_BASE` | `http://127.0.0.1:8000` | Backend API base URL. |

---

## 📡 REST API Reference

### 1. `POST /analyze`
Runs the complete multi-stage pipeline: preprocessing $\rightarrow$ detection $\rightarrow$ cell recognition $\rightarrow$ audio generation.

**Request Body (`application/json`)**:
```json
{
  "image": "data:image/jpeg;base64,...",
  "include_audio": true,
  "debug": true,
  "debug_stage": "translated"
}
```

**Response (`200 OK`)**:
```json
{
  "text": "hello world",
  "dots_detected": 48,
  "audio_base64": "UklGRi...",
  "audio_content_type": "audio/mpeg",
  "dots": [{"x": 120, "y": 85, "radius": 4.5, "confidence": 0.92}],
  "cells": [{"char": "h", "bbox": {"x": 110, "y": 75, "width": 30, "height": 45}}],
  "confidence": 0.89,
  "latency_ms": 72,
  "candidate_count": 55,
  "rejected_count": 7,
  "false_positive_rate": 0.05
}
```

### 2. `POST /analyze-frame`
Optimized lightweight endpoint designed for fast continuous Live Scan without generating audio streams on every tick.

### 3. `POST /speak`
Synthesizes speech audio for arbitrary input text.

**Request Body (`application/json`)**:
```json
{
  "text": "Accessibility for everyone",
  "offline": false
}
```

### 4. `POST /dataset/save`
Stores captured frame and bounding boxes for dataset curation.

### 5. `GET /dataset/export-yolo`
Converts all captured samples into standard YOLO-format bounding box annotations (`0 <cx> <cy> <w> <h>`).

### 6. `GET /health`
Returns `{"status": "ok"}` for container liveness and health checks.

---

## ☁️ Deployment Guide

### Deploy Backend to Render
1. Connect your repository to [Render](https://render.com).
2. Create a new **Web Service** using the provided [`render.yaml`](file:///home/hp/braille/render.yaml) blueprint.
3. Set environment variable `TTS_MODE=online` (since cloud containers lack physical audio drivers).

### Deploy Frontend to Vercel
1. Import the `/frontend` directory to [Vercel](https://vercel.com).
2. Add environment variable `NEXT_PUBLIC_API_BASE` pointing to your deployed backend URL (e.g. `https://braille-backend.onrender.com`).
3. Deploy!

---

## 🧪 Testing the Pipeline

To run an automated test on any sample image:
```bash
cd backend
source venv/bin/activate
python test_pipeline.py path/to/sample_image.jpg
```

---

## 🔮 Future Roadmap

- [x] Real-time continuous Live Scan Mode (~900ms loop)
- [x] Multi-stage Debug Canvas Overlay with selectable views
- [x] Dataset recording & YOLO export integration
- [ ] **Grade-2 Braille Translation**: Multi-cell contractions and linguistic shorthand.
- [ ] **Homography Perspective Correction**: Automatic quadrilateral document de-warping.
- [ ] **Hardware Torch API**: Flashlight activation via `MediaStreamTrack.applyConstraints()`.
- [ ] **Deep Learning Model (YOLOv8/v11)**: Integration of a custom-trained model via [`ai_detector.py`](file:///home/hp/braille/backend/modules/ai_detector.py).

---

## 📄 License
This project is licensed under the MIT License.
