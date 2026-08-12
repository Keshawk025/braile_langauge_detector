"use client";

import SpeechControls from "./SpeechControls";
import type { AnalyzeResponse } from "@/lib/api";

interface TranslationPanelProps {
  text: string;
  dotsDetected: number | null;
  audioBase64?: string;
  audioContentType?: string;
  history: string[];
  result: AnalyzeResponse | null;
}

export default function TranslationPanel({ text, dotsDetected, audioBase64, audioContentType, history, result }: TranslationPanelProps) {
  const confidence = result ? Math.round(result.confidence * 100) : 0;
  const falsePositiveRate = result?.false_positive_rate ? Math.round(result.false_positive_rate * 100) : 0;

  return (
    <aside className="flex min-h-[460px] flex-col rounded-[1.25rem] border border-black/10 bg-white p-4 shadow-[0_18px_60px_rgba(22,22,22,0.1)] sm:p-5 lg:min-h-0">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.22em] text-[#28666e]">
            Output
          </p>
          <h2 className="mt-1 text-2xl font-black text-[#161616]">Translation</h2>
        </div>
        {dotsDetected !== null && (
          <div className="rounded-full bg-[#e7f5f2] px-3 py-2 text-sm font-black text-[#17695e]">
            {dotsDetected} dots
          </div>
        )}
      </div>
      
      <div 
        className="min-h-[180px] flex-1 overflow-y-auto rounded-2xl bg-[#f7f7f4] p-5 sm:p-6"
        aria-live="polite"
      >
        <p className={`font-black leading-tight text-[#111] ${text ? "text-4xl sm:text-5xl" : "text-3xl text-[#777] sm:text-4xl"}`}>
          {text || "Waiting for scan..."}
        </p>
      </div>

      <SpeechControls audioBase64={audioBase64} audioContentType={audioContentType} />

      {result?.debug_image_base64 && (
        <div className="mt-4 overflow-hidden rounded-2xl bg-[#111]">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={`data:image/jpeg;base64,${result.debug_image_base64}`}
            alt="Selected debug visualization"
            className="max-h-56 w-full object-contain"
          />
        </div>
      )}

      <div className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Latency</p>
          <p className="mt-1 text-xl font-black text-[#111]">{result?.latency_ms ?? 0} ms</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Cells</p>
          <p className="mt-1 text-xl font-black text-[#111]">{result?.cells.length ?? 0}</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Words</p>
          <p className="mt-1 text-xl font-black text-[#111]">{result?.words_translated ?? 0}</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Confidence</p>
          <p className="mt-1 text-xl font-black text-[#111]">{confidence}%</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Rejected</p>
          <p className="mt-1 text-xl font-black text-[#111]">{result?.rejected_count ?? 0}</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">FP est.</p>
          <p className="mt-1 text-xl font-black text-[#111]">{falsePositiveRate}%</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">ROI</p>
          <p className="mt-1 text-xl font-black text-[#111]">{result?.roi?.source === "document" ? "Doc" : "Crop"}</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Gap</p>
          <p className="mt-1 text-xl font-black text-[#111]">{Math.round(result?.geometry?.dot_gap ?? 0)}</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Radius</p>
          <p className="mt-1 text-xl font-black text-[#111]">{Math.round(result?.calibration?.median_radius ?? 0)}</p>
        </div>
        <div className="rounded-2xl bg-[#f7f7f4] p-3">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#777]">Tol.</p>
          <p className="mt-1 text-xl font-black text-[#111]">{Math.round(result?.calibration?.tolerance ?? 0)}</p>
        </div>
      </div>

      <div className="mt-5 border-t border-black/10 pt-5">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-black uppercase tracking-[0.18em] text-[#555]">
            History
          </h3>
          <span className="text-sm font-bold text-[#777]">{history.length}</span>
        </div>
        <ul className="max-h-48 space-y-2 overflow-y-auto pr-1">
          {history.length === 0 ? (
            <li className="rounded-xl border border-dashed border-black/15 p-4 text-sm font-medium text-[#777]">
              Previous translations will appear here.
            </li>
          ) : (
            history.map((item, idx) => (
              <li key={idx} className="rounded-xl bg-[#f7f7f4] p-3 text-base font-semibold text-[#222]">
                {item}
              </li>
            ))
          )}
        </ul>
      </div>
    </aside>
  );
}
