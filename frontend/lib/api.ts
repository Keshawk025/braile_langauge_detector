const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "/api";

export interface BrailleDot {
  x: number;
  y: number;
  size: number;
  radius?: number;
  confidence?: number;
  source?: string;
  bbox?: { x: number; y: number; width: number; height: number };
}

export interface BrailleCell {
  index: number;
  bits: number[];
  pattern: string;
  char: string;
  bbox: { x: number; y: number; width: number; height: number } | null;
  dot_count: number;
  confidence: number;
}

export interface AnalyzeResponse {
  text: string;
  dots_detected: number;
  audio_base64: string;
  audio_content_type?: string;
  dots: BrailleDot[];
  cells: BrailleCell[];
  confidence: number;
  geometry?: { dot_gap: number; row_count: number; cell_pitch: number };
  roi?: { x: number; y: number; width: number; height: number; source?: string };
  calibration?: {
    median_radius: number;
    min_radius: number;
    max_radius: number;
    dot_gap: number;
    tolerance: number;
    sample_size: number;
  };
  candidate_count?: number;
  rejected_count?: number;
  false_positive_rate?: number;
  latency_ms: number;
  image_width: number;
  image_height: number;
  words_translated: number;
  debug_image_base64?: string;
}

interface AnalyzeOptions {
  includeAudio?: boolean;
  debug?: boolean;
  debugStage?: string;
  realtime?: boolean;
}

export async function analyzeImage(imageBase64: string, options: AnalyzeOptions = {}): Promise<AnalyzeResponse> {
  const endpoint = options.realtime ? "analyze-frame" : "analyze";

  const res = await fetch(`${API_BASE}/${endpoint}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      image: imageBase64,
      include_audio: options.includeAudio ?? true,
      debug: options.debug ?? false,
      debug_stage: options.debugStage ?? "translated"
    })
  });
  
  if (!res.ok) {
    throw new Error("Failed to analyze image");
  }

  const data = await res.json();
  if ("error" in data) {
    throw new Error(data.error || "Failed to analyze image");
  }

  return data;
}

export async function saveDatasetSample(payload: {
  image: string;
  dots: BrailleDot[];
  cells: BrailleCell[];
  text: string;
  notes?: string;
  corrected?: boolean;
}): Promise<{ id: string; image_path: string; label_path: string }> {
  const res = await fetch(`${API_BASE}/dataset/save`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });

  if (!res.ok) {
    throw new Error("Failed to save dataset sample");
  }

  return res.json();
}

export async function exportYoloLabels(): Promise<{ exported: number; path: string }> {
  const res = await fetch(`${API_BASE}/dataset/export-yolo`);

  if (!res.ok) {
    throw new Error("Failed to export YOLO labels");
  }

  return res.json();
}

export async function speakText(text: string, offline = true): Promise<Blob> {
  const res = await fetch(`${API_BASE}/speak`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ text, offline })
  });
  
  if (!res.ok) {
    throw new Error("Failed to generate speech");
  }
  
  return res.blob();
}
