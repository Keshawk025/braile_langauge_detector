"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { analyzeImage, exportYoloLabels, saveDatasetSample, type AnalyzeResponse } from "../lib/api";

interface CameraFeedProps {
  onTranslationResult: (result: AnalyzeResponse) => void;
}

export default function CameraFeed({ onTranslationResult }: CameraFeedProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const overlayRef = useRef<HTMLCanvasElement>(null);
  const liveTimerRef = useRef<number | null>(null);
  const [mounted, setMounted] = useState(false);
  const [isScanning, setIsScanning] = useState(false);
  const [isLive, setIsLive] = useState(false);
  const [debugMode, setDebugMode] = useState(true);
  const [debugStage, setDebugStage] = useState("translated");
  const [cameraReady, setCameraReady] = useState(false);
  const [statusMessage, setStatusMessage] = useState("Starting camera...");
  const [frameStats, setFrameStats] = useState({ fps: 0, latency: 0, dots: 0 });
  const [lastFrame, setLastFrame] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<AnalyzeResponse | null>(null);
  const [correctedText, setCorrectedText] = useState("");

  // Set mounted=true only after first client render — this makes the SSR
  // and initial client render identical (both disabled), then the client
  // updates to the real camera state, eliminating the hydration mismatch.
  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    let activeStream: MediaStream | null = null;

    async function setupCamera() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
          video: { facingMode: "environment" } 
        });
        activeStream = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.onloadedmetadata = () => {
            setCameraReady(true);
            setStatusMessage("Camera ready");
          };
        }
      } catch (err) {
        console.error("Error accessing camera:", err);
        setStatusMessage("Camera access is required to scan Braille.");
      }
    }
    setupCamera();

    return () => {
      activeStream?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const drawOverlay = useCallback((result: AnalyzeResponse) => {
    const overlay = overlayRef.current;
    const video = videoRef.current;
    if (!overlay || !video) return;

    const rect = video.getBoundingClientRect();
    overlay.width = rect.width;
    overlay.height = rect.height;

    const ctx = overlay.getContext("2d");
    if (!ctx) return;

    ctx.clearRect(0, 0, overlay.width, overlay.height);
    if (!debugMode || !result.image_width || !result.image_height) return;

    const scaleX = overlay.width / result.image_width;
    const scaleY = overlay.height / result.image_height;

    ctx.lineWidth = 2;
    ctx.font = "12px Arial";

    result.dots.forEach((dot) => {
      const x = dot.x * scaleX;
      const y = dot.y * scaleY;
      const radius = Math.max(4, (dot.radius || dot.size / 2 || 5) * Math.min(scaleX, scaleY));
      ctx.strokeStyle = "#2fb7a1";
      ctx.fillStyle = "rgba(47, 183, 161, 0.18)";
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    });

    if (result.roi) {
      ctx.strokeStyle = "#ffb000";
      ctx.lineWidth = 3;
      ctx.strokeRect(
        result.roi.x * scaleX,
        result.roi.y * scaleY,
        result.roi.width * scaleX,
        result.roi.height * scaleY,
      );
    }

    result.cells.forEach((cell) => {
      if (!cell.bbox) return;
      const x = cell.bbox.x * scaleX;
      const y = cell.bbox.y * scaleY;
      const width = cell.bbox.width * scaleX;
      const height = cell.bbox.height * scaleY;

      ctx.strokeStyle = "#f0d56c";
      ctx.strokeRect(x, y, width, height);
      ctx.fillStyle = "#f0d56c";
      ctx.fillText(cell.char, x, Math.max(12, y - 4));
    });
  }, [debugMode]);

  const getFrame = useCallback(() => {
    if (!videoRef.current || !canvasRef.current) return null;

    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!video.videoWidth || !video.videoHeight) return null;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;

    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg", 0.82);
  }, []);

  const analyzeCurrentFrame = useCallback(async (includeAudio: boolean, realtime = false) => {
    const base64Image = getFrame();
    if (!base64Image) return;

    const started = performance.now();

    try {
      const res = await analyzeImage(base64Image, {
        includeAudio,
        debug: debugMode,
        debugStage,
        realtime,
      });
      onTranslationResult(res);
      setLastFrame(base64Image);
      setLastResult(res);
      setCorrectedText(res.text);
      drawOverlay(res);
      const elapsed = performance.now() - started;
      setFrameStats({
        fps: elapsed > 0 ? Math.round(1000 / elapsed) : 0,
        latency: res.latency_ms,
        dots: res.dots_detected,
      });
      setStatusMessage("Camera ready");
    } catch (e) {
      console.error("Failed to analyze", e);
      setStatusMessage("Scan failed. Check the backend and try again.");
    }
  }, [debugMode, debugStage, drawOverlay, getFrame, onTranslationResult]);

  const captureImage = async () => {
    setIsScanning(true);
    await analyzeCurrentFrame(true, false);
    setIsScanning(false);
  };

  const runDemoScan = async () => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    canvas.width = 360;
    canvas.height = 220;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.fillStyle = "#f8f7f2";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#191919";

    const demoDots = [
      [60, 52], [60, 88], [96, 88],
      [150, 52], [150, 88],
      [240, 52], [240, 88], [276, 52],
    ];

    demoDots.forEach(([x, y]) => {
      ctx.beginPath();
      ctx.arc(x, y, 9, 0, Math.PI * 2);
      ctx.fill();
    });

    setIsScanning(true);
    try {
      const res = await analyzeImage(canvas.toDataURL("image/jpeg", 0.9), {
        includeAudio: true,
        debug: debugMode,
        debugStage,
      });
      onTranslationResult(res);
      setLastFrame(canvas.toDataURL("image/jpeg", 0.9));
      setLastResult(res);
      setCorrectedText(res.text);
      drawOverlay(res);
      setFrameStats({
        fps: 0,
        latency: res.latency_ms,
        dots: res.dots_detected,
      });
      setStatusMessage("Demo scan complete");
    } catch (e) {
      console.error("Demo scan failed", e);
      setStatusMessage("Demo scan failed. Check the backend and try again.");
    } finally {
      setIsScanning(false);
    }
  };

  const saveSample = async () => {
    if (!lastFrame || !lastResult) {
      setStatusMessage("Capture a frame before saving a dataset sample.");
      return;
    }

    try {
      const saved = await saveDatasetSample({
        image: lastFrame,
        dots: lastResult.dots,
        cells: lastResult.cells,
        text: correctedText.trim() || lastResult.text,
        corrected: correctedText.trim() !== "" && correctedText.trim() !== lastResult.text,
      });
      setStatusMessage(`Saved sample ${saved.id}`);
    } catch (e) {
      console.error("Dataset save failed", e);
      setStatusMessage("Could not save dataset sample.");
    }
  };

  const exportLabels = async () => {
    try {
      const exported = await exportYoloLabels();
      setStatusMessage(`Exported ${exported.exported} YOLO labels`);
    } catch (e) {
      console.error("YOLO export failed", e);
      setStatusMessage("Could not export YOLO labels.");
    }
  };

  useEffect(() => {
    if (!isLive || !cameraReady) {
      if (liveTimerRef.current) {
        window.clearInterval(liveTimerRef.current);
        liveTimerRef.current = null;
      }
      return;
    }

    liveTimerRef.current = window.setInterval(() => {
      if (!isScanning) {
        void analyzeCurrentFrame(false, true);
      }
    }, 900);

    return () => {
      if (liveTimerRef.current) {
        window.clearInterval(liveTimerRef.current);
        liveTimerRef.current = null;
      }
    };
  }, [analyzeCurrentFrame, cameraReady, isLive, isScanning]);

  return (
    <section className="relative min-h-[58svh] overflow-hidden rounded-[1.25rem] bg-[#111] shadow-[0_24px_80px_rgba(22,22,22,0.18)] sm:min-h-[620px] lg:min-h-0">
      <video 
        ref={videoRef} 
        autoPlay 
        playsInline 
        muted
        className="absolute inset-0 h-full w-full object-cover"
        aria-label="Live camera feed"
      />
      <canvas ref={canvasRef} className="hidden" />
      <canvas ref={overlayRef} className="pointer-events-none absolute inset-0 z-10 h-full w-full" />

      <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(180deg,rgba(0,0,0,0.18)_0%,rgba(0,0,0,0)_38%,rgba(0,0,0,0.72)_100%)]" />

      <div className="absolute left-4 right-4 top-4 z-20 flex items-center justify-between gap-3 sm:left-6 sm:right-6 sm:top-6">
        <div className="rounded-full bg-black/55 px-3 py-2 text-xs font-bold uppercase tracking-[0.18em] text-white backdrop-blur">
          {isLive ? "Live scan" : "Manual scan"}
        </div>
        <div className="rounded-full bg-white/90 px-3 py-2 text-xs font-bold text-[#111] shadow-sm">
          {cameraReady ? "Ready" : statusMessage}
        </div>
      </div>

      <div className="absolute left-4 top-16 z-20 flex gap-2 sm:left-6 sm:top-20">
        <span className="rounded-full bg-black/50 px-3 py-2 text-xs font-bold text-white backdrop-blur">
          {frameStats.fps} FPS
        </span>
        <span className="rounded-full bg-black/50 px-3 py-2 text-xs font-bold text-white backdrop-blur">
          {frameStats.latency} ms
        </span>
        <span className="rounded-full bg-black/50 px-3 py-2 text-xs font-bold text-white backdrop-blur">
          {frameStats.dots} dots
        </span>
      </div>

      <div className="absolute right-4 top-16 z-20 sm:right-6 sm:top-20">
        <label className="sr-only" htmlFor="debug-stage">Debug stage</label>
        <select
          id="debug-stage"
          value={debugStage}
          onChange={(event) => setDebugStage(event.target.value)}
          className="h-10 rounded-full border border-white/20 bg-black/55 px-3 text-xs font-bold text-white backdrop-blur focus:outline-none focus:ring-4 focus:ring-white/30"
        >
          <option value="raw_threshold">Raw threshold</option>
          <option value="contours">Contours</option>
          <option value="filtered_dots">Filtered dots</option>
          <option value="grouped_cells">Grouped cells</option>
          <option value="translated">Translated cells</option>
        </select>
      </div>

      <div className="pointer-events-none absolute inset-x-8 top-1/2 h-px bg-white/45" />
      <div className="pointer-events-none absolute left-1/2 top-8 h-[calc(100%-10rem)] w-px bg-white/20" />

      {isScanning && (
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center bg-black/64">
          <div className="h-16 w-16 animate-spin rounded-full border-4 border-white/80 border-t-[#2fb7a1]" />
          <p className="mt-5 text-xl font-black text-white">Scanning</p>
        </div>
      )}

      <div className="absolute inset-x-0 bottom-0 z-20 flex flex-col gap-4 p-4 sm:p-6">
        <p className="max-w-lg text-sm font-medium leading-6 text-white/82">
          Keep the Braille dots inside the guide lines for the clearest read.
        </p>
        <div className="grid gap-2 rounded-2xl bg-black/35 p-2 backdrop-blur sm:grid-cols-[1fr_auto]">
          <label className="sr-only" htmlFor="corrected-text">Corrected label text</label>
          <input
            id="corrected-text"
            value={correctedText}
            onChange={(event) => setCorrectedText(event.target.value)}
            placeholder="Correct text before saving sample"
            className="h-11 rounded-full border border-white/15 bg-white/12 px-4 text-sm font-semibold text-white placeholder:text-white/55 focus:outline-none focus:ring-4 focus:ring-white/25"
          />
          <button
            type="button"
            onClick={saveSample}
            className="h-11 rounded-full bg-white px-5 text-sm font-black text-black transition hover:bg-[#f5f5f5] focus:outline-none focus:ring-4 focus:ring-white/30"
          >
            Save label
          </button>
        </div>
        <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
          <button 
            onClick={captureImage} 
            disabled={!mounted || isScanning || !cameraReady}
            aria-label="Capture and translate Braille"
            className="col-span-2 h-14 rounded-full bg-white px-6 text-base font-black text-black shadow-[0_16px_40px_rgba(0,0,0,0.28)] transition duration-200 hover:-translate-y-0.5 hover:bg-[#f5f5f5] focus:outline-none focus:ring-4 focus:ring-[#2fb7a1]/60 disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-55 sm:col-span-1 sm:h-16 sm:px-10 sm:text-lg"
          >
            {mounted && isScanning ? "Scanning..." : "Capture Braille"}
          </button>
          <button
            type="button"
            onClick={() => setIsLive((value) => !value)}
            disabled={!mounted || !cameraReady}
            className={`h-12 rounded-full px-5 text-sm font-black transition focus:outline-none focus:ring-4 focus:ring-[#2fb7a1]/50 disabled:cursor-not-allowed disabled:opacity-55 sm:h-16 ${mounted && isLive ? "bg-[#2fb7a1] text-black" : "bg-black/60 text-white backdrop-blur"}`}
          >
            {mounted && isLive ? "Pause live" : "Start live"}
          </button>
          <button
            type="button"
            onClick={() => setDebugMode((value) => !value)}
            className={`h-12 rounded-full px-5 text-sm font-black transition focus:outline-none focus:ring-4 focus:ring-white/30 sm:h-16 ${debugMode ? "bg-[#f0d56c] text-black" : "bg-black/60 text-white backdrop-blur"}`}
          >
            Overlay
          </button>
          <button
            type="button"
            onClick={runDemoScan}
            className="h-12 rounded-full bg-white/16 px-5 text-sm font-black text-white backdrop-blur transition hover:bg-white/24 focus:outline-none focus:ring-4 focus:ring-white/30 sm:h-16"
          >
            Demo
          </button>
          <button
            type="button"
            onClick={saveSample}
            className="h-12 rounded-full bg-white/16 px-5 text-sm font-black text-white backdrop-blur transition hover:bg-white/24 focus:outline-none focus:ring-4 focus:ring-white/30 sm:h-16"
          >
            Save sample
          </button>
          <button
            type="button"
            onClick={exportLabels}
            className="h-12 rounded-full bg-white/16 px-5 text-sm font-black text-white backdrop-blur transition hover:bg-white/24 focus:outline-none focus:ring-4 focus:ring-white/30 sm:h-16"
          >
            Export YOLO
          </button>
        </div>
      </div>
    </section>
  );
}
