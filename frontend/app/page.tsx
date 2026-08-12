"use client";

import { useState } from "react";
import CameraFeed from "@/components/CameraFeed";
import TranslationPanel from "@/components/TranslationPanel";
import type { AnalyzeResponse } from "@/lib/api";

export default function Home() {
  const [currentText, setCurrentText] = useState("");
  const [dots, setDots] = useState<number | null>(null);
  const [audioBase64, setAudioBase64] = useState<string | undefined>();
  const [audioContentType, setAudioContentType] = useState("audio/mpeg");
  const [history, setHistory] = useState<string[]>([]);
  const [latestResult, setLatestResult] = useState<AnalyzeResponse | null>(null);

  const handleTranslationResult = (result: AnalyzeResponse) => {
    const { text, dots_detected: dotsCount, audio_base64: audio } = result;

    if (text && text !== currentText && currentText) {
      setHistory(prev => [currentText, ...prev]);
    }
    setCurrentText(text);
    setDots(dotsCount);
    setLatestResult(result);
    if (audio) {
      setAudioBase64(audio);
      setAudioContentType(result.audio_content_type || "audio/mpeg");
    }
    
    if (audio) {
      try {
        const audioEl = new Audio(`data:${result.audio_content_type || "audio/mpeg"};base64,${audio}`);
        audioEl.play().catch(e => console.log("Autoplay blocked by browser:", e));
      } catch (e) {
        console.error("Could not play audio", e);
      }
    }
  };

  return (
    <main className="min-h-screen bg-[#f4f2ed] text-[#161616]">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8 lg:py-6">
        <header className="flex flex-col gap-3 border-b border-black/10 pb-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.28em] text-[#28666e]">
              Braille-to-speech reader
            </p>
            <h1 className="mt-2 text-4xl font-black tracking-normal text-[#111] sm:text-5xl lg:text-6xl">
              BrailleVision
            </h1>
          </div>
          <p className="max-w-md text-sm font-medium leading-6 text-[#555] sm:text-right">
            Aim the camera at a Braille label, capture a frame, and listen to the translation.
          </p>
        </header>

        <div className="grid flex-1 grid-cols-1 gap-4 py-4 lg:grid-cols-[minmax(0,1.2fr)_minmax(360px,0.8fr)] lg:gap-6 lg:py-6">
          <CameraFeed onTranslationResult={handleTranslationResult} />
          <TranslationPanel 
            text={currentText} 
            dotsDetected={dots} 
            audioBase64={audioBase64} 
            audioContentType={audioContentType}
            history={history} 
            result={latestResult}
          />
        </div>
      </div>
    </main>
  );
}
