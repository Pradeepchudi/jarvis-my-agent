import React, { useEffect, useState } from 'react';
import { Mic, MicOff } from 'lucide-react';
import { JarvisVoiceState } from '../types';

interface VoiceWaveformProps {
  voiceState: JarvisVoiceState;
  onToggleMic: () => void;
}

export const VoiceWaveform: React.FC<VoiceWaveformProps> = ({
  voiceState,
  onToggleMic,
}) => {
  const isListening = voiceState === 'listening';
  const isSpeaking = voiceState === 'speaking';
  const isProcessing = voiceState === 'processing';

  // Symmetrical bars count (e.g. 15 on left + 1 center + 15 on right = 31 bars)
  const halfCount = 14;
  const totalBars = halfCount * 2 + 1;

  // Waveform height values
  const [barHeights, setBarHeights] = useState<number[]>(
    Array.from({ length: totalBars }, () => 6)
  );

  useEffect(() => {
    let frameId: number;
    let tick = 0;

    const updateWaveform = () => {
      tick += 0.08;
      const newHeights: number[] = [];

      // Generate heights for half and mirror for perfect center symmetry
      const halfHeights: number[] = [];

      for (let i = 0; i <= halfCount; i++) {
        // distanceFromCenter: 0 at center, 1 at edge
        const distNorm = i / halfCount; 
        let h = 4;

        if (isListening) {
          // Energetic voice reaction
          const wave1 = Math.sin(tick * 2 + i * 0.45);
          const wave2 = Math.cos(tick * 3.5 - i * 0.3);
          const raw = Math.abs(wave1 * 0.6 + wave2 * 0.4);
          const taper = 1 - Math.pow(distNorm, 1.4); // higher in middle, taper to ends
          h = Math.max(4, Math.round(raw * 36 * taper + 4));
        } else if (isSpeaking) {
          // Cadence speech reaction
          const wave = Math.sin(tick * 2.8 + i * 0.6);
          const raw = Math.abs(wave);
          const taper = 1 - Math.pow(distNorm, 1.2);
          h = Math.max(4, Math.round(raw * 28 * taper + 4));
        } else if (isProcessing) {
          // Rapid scanning pulse
          const scan = Math.sin(tick * 4 + i * 0.8);
          h = Math.max(4, Math.round(Math.abs(scan) * 16 + 4));
        } else {
          // Idle gentle breathing
          const idleWave = Math.sin(tick * 0.8 + i * 0.25);
          const taper = 1 - distNorm * 0.5;
          h = Math.max(3, Math.round((idleWave * 0.5 + 0.5) * 10 * taper + 3));
        }

        halfHeights.push(h);
      }

      // Build symmetrical array: reverse of half (excluding center) + center + rest
      for (let i = halfCount; i >= 1; i--) {
        newHeights.push(halfHeights[i]);
      }
      for (let i = 0; i <= halfCount; i++) {
        newHeights.push(halfHeights[i]);
      }

      setBarHeights(newHeights);
      frameId = requestAnimationFrame(updateWaveform);
    };

    frameId = requestAnimationFrame(updateWaveform);
    return () => cancelAnimationFrame(frameId);
  }, [isListening, isSpeaking, isProcessing]);

  return (
    <div className="flex flex-col items-center justify-center mt-3 select-none">
      {/* 1. Horizontal Audio Waveform (Symmetrical around center) */}
      <div 
        className="w-full max-w-[340px] h-10 flex items-center justify-center space-x-1 px-4 py-1"
        aria-label="JARVIS Voice Audio Waveform"
      >
        {barHeights.map((height, idx) => {
          // Center bars have stronger brightness
          const distanceFromCenter = Math.abs(idx - halfCount);
          const opacity = Math.max(0.35, 1 - (distanceFromCenter / halfCount) * 0.55);

          return (
            <div
              key={idx}
              className="w-[3px] rounded-full bg-cyan-400 transition-all duration-75"
              style={{
                height: `${height}px`,
                opacity: opacity,
                boxShadow: isListening || isSpeaking 
                  ? '0 0 8px #00f0ff' 
                  : '0 0 3px rgba(0, 240, 255, 0.4)',
              }}
            />
          );
        })}
      </div>

      {/* 2. Circular Microphone Button */}
      <div className="mt-3 relative flex items-center justify-center">
        {/* Animated pulse rings when listening */}
        {isListening && (
          <div className="absolute inset-0 rounded-full bg-cyan-400/20 animate-ping" />
        )}

        <button
          onClick={onToggleMic}
          type="button"
          title={isListening ? 'Stop listening' : 'Click to speak to JARVIS (or press Space)'}
          className={`relative w-12 h-12 rounded-full flex items-center justify-center border transition-all duration-300 group cursor-pointer ${
            isListening
              ? 'bg-cyan-500/25 border-cyan-300 shadow-[0_0_20px_#00f0ff] scale-105'
              : 'bg-[#06111A]/80 border-cyan-500/40 hover:border-cyan-300 hover:bg-cyan-950/40 shadow-[0_0_12px_rgba(0,240,255,0.2)]'
          }`}
        >
          {isListening ? (
            <Mic className="w-5 h-5 text-cyan-200 drop-shadow-[0_0_8px_#00f0ff]" />
          ) : (
            <Mic className="w-5 h-5 text-cyan-400/90 group-hover:text-cyan-200 group-hover:drop-shadow-[0_0_6px_rgba(0,240,255,0.8)] transition-all" />
          )}
        </button>
      </div>

      {/* 3. Below Microphone: "Listening..." */}
      <div className="mt-2 h-5 flex items-center justify-center">
        {isListening ? (
          <div className="flex items-center space-x-1.5 text-xs font-rajdhani tracking-widest text-cyan-300 font-semibold uppercase animate-pulse">
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-[0_0_6px_#00f0ff]" />
            <span>Listening...</span>
          </div>
        ) : isSpeaking ? (
          <div className="flex items-center space-x-1.5 text-xs font-rajdhani tracking-widest text-cyan-300/90 uppercase">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_#34d399]" />
            <span>Vocalizing Response</span>
          </div>
        ) : (
          <span className="text-[11px] font-rajdhani tracking-wider text-cyan-200/50 uppercase">
            Ready for input
          </span>
        )}
      </div>
    </div>
  );
};
