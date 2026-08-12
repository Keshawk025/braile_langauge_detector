"use client";

import { useState } from "react";

interface SpeechControlsProps {
  audioBase64?: string;
  audioContentType?: string;
}

export default function SpeechControls({ audioBase64, audioContentType = "audio/mpeg" }: SpeechControlsProps) {
  const [isMuted, setIsMuted] = useState(false);

  const playAudio = () => {
    if (isMuted || !audioBase64) return;
    const audio = new Audio(`data:${audioContentType};base64,${audioBase64}`);
    audio.play();
  };

  return (
    <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-[1fr_auto_auto]">
      <button 
        onClick={playAudio} 
        disabled={!audioBase64}
        aria-label="Play translation audio"
        className="col-span-2 h-12 rounded-full bg-[#28666e] px-5 text-sm font-black text-white transition duration-200 hover:bg-[#1e535a] focus:outline-none focus:ring-4 focus:ring-[#28666e]/25 disabled:cursor-not-allowed disabled:opacity-45 sm:col-span-1"
      >
        Play audio
      </button>

      <button 
        onClick={() => setIsMuted(!isMuted)} 
        aria-label={isMuted ? "Unmute audio" : "Mute audio"}
        className={`h-12 rounded-full px-5 text-sm font-black transition duration-200 focus:outline-none focus:ring-4 focus:ring-black/10 ${
          isMuted 
            ? "bg-[#ffe7df] text-[#9f3320] hover:bg-[#ffd9cd]" 
            : "bg-[#ededed] text-[#222] hover:bg-[#e1e1e1]"
        }`}
      >
        {isMuted ? "Unmute" : "Mute"}
      </button>

      <button 
        onClick={playAudio} 
        disabled={!audioBase64}
        aria-label="Replay last translation"
        className="h-12 rounded-full bg-[#f0d56c] px-5 text-sm font-black text-[#2a2300] transition duration-200 hover:bg-[#e8c94e] focus:outline-none focus:ring-4 focus:ring-[#f0d56c]/35 disabled:cursor-not-allowed disabled:opacity-45"
      >
        Replay
      </button>
    </div>
  );
}
