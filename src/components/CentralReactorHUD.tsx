import React from 'react';
import { JarvisVoiceState } from '../types';

interface CentralReactorHUDProps {
  voiceState: JarvisVoiceState;
}

export const CentralReactorHUD: React.FC<CentralReactorHUDProps> = ({ voiceState }) => {
  const isListening = voiceState === 'listening';
  const isSpeaking = voiceState === 'speaking';
  const isProcessing = voiceState === 'processing';

  return (
    <div className="flex flex-col items-center justify-center relative select-none">
      {/* Top Greeting */}
      <h2 className="font-orbitron text-base md:text-lg lg:text-xl font-bold tracking-[0.28em] text-cyan-300 drop-shadow-[0_0_12px_rgba(0,240,255,0.6)] uppercase text-center mb-4 transition-all">
        SIR, HOW CAN I HELP YOU TODAY?
      </h2>

      {/* Futuristic Circular Reactor Container */}
      <div className="relative w-[280px] h-[280px] sm:w-[320px] sm:h-[320px] md:w-[360px] md:h-[360px] flex items-center justify-center">
        
        {/* Subtle radial background glow */}
        <div 
          className={`absolute inset-0 rounded-full transition-all duration-700 pointer-events-none ${
            isListening 
              ? 'bg-cyan-500/20 blur-2xl scale-110' 
              : isSpeaking 
              ? 'bg-cyan-400/25 blur-2xl scale-115' 
              : 'bg-cyan-500/10 blur-xl scale-100'
          }`} 
        />

        {/* Technical Vector Arc Reactor */}
        <svg 
          viewBox="0 0 400 400" 
          className="w-full h-full drop-shadow-[0_0_20px_rgba(0,240,255,0.25)] relative"
        >
          <defs>
            {/* Radial glow gradient */}
            <radialGradient id="reactorCoreGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.22" />
              <stop offset="60%" stopColor="#042036" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#02070D" stopOpacity="0.85" />
            </radialGradient>
            
            <linearGradient id="cyanRingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.9" />
              <stop offset="50%" stopColor="#0284c7" stopOpacity="0.5" />
              <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.9" />
            </linearGradient>

            {/* Glowing filter */}
            <filter id="hudGlowFilter" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* 1. Outermost subtle boundary ring with tick marks */}
          <circle 
            cx="200" 
            cy="200" 
            r="192" 
            fill="none" 
            stroke="#00f0ff" 
            strokeOpacity="0.15" 
            strokeWidth="1" 
          />
          
          {/* Subtle angle markings at 45° intervals */}
          {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => (
            <line
              key={deg}
              x1={200 + 192 * Math.cos((deg * Math.PI) / 180)}
              y1={200 + 192 * Math.sin((deg * Math.PI) / 180)}
              x2={200 + 185 * Math.cos((deg * Math.PI) / 180)}
              y2={200 + 185 * Math.sin((deg * Math.PI) / 180)}
              stroke="#00f0ff"
              strokeOpacity="0.4"
              strokeWidth="1.2"
            />
          ))}

          {/* 2. Outer Segmented Brackets (Rotating slowly) */}
          <g 
            className={`transition-all duration-1000 ${
              isListening ? 'animate-spin-medium' : 'animate-spin-slow'
            }`} 
            style={{ transformOrigin: 'center' }}
          >
            {/* 4 Outer Arc Segments */}
            <circle 
              cx="200" 
              cy="200" 
              r="178" 
              fill="none" 
              stroke="#00f0ff" 
              strokeOpacity="0.65" 
              strokeWidth="2.5" 
              strokeDasharray="90 35 90 35 90 35 90 35"
              filter="url(#hudGlowFilter)"
            />
            {/* Corner Node Dots */}
            {[20, 110, 200, 290].map((deg) => (
              <circle
                key={deg}
                cx={200 + 178 * Math.cos((deg * Math.PI) / 180)}
                cy={200 + 178 * Math.sin((deg * Math.PI) / 180)}
                r="3"
                fill="#ffffff"
                stroke="#00f0ff"
                strokeWidth="1.5"
                filter="url(#hudGlowFilter)"
              />
            ))}
          </g>

          {/* 3. Outer-Mid Technical Dashed Ring (Reverse Rotation) */}
          <g 
            className={`transition-all duration-1000 ${
              isSpeaking ? 'animate-spin-medium' : 'animate-spin-reverse'
            }`} 
            style={{ transformOrigin: 'center' }}
          >
            <circle 
              cx="200" 
              cy="200" 
              r="160" 
              fill="none" 
              stroke="#38bdf8" 
              strokeOpacity="0.45" 
              strokeWidth="1.5" 
              strokeDasharray="6 4" 
            />
            {/* Key arc highlights */}
            <circle 
              cx="200" 
              cy="200" 
              r="150" 
              fill="none" 
              stroke="#00f0ff" 
              strokeOpacity="0.8" 
              strokeWidth="2" 
              strokeDasharray="40 180" 
              filter="url(#hudGlowFilter)"
            />
          </g>

          {/* 4. Concentric Structural Rings */}
          <circle 
            cx="200" 
            cy="200" 
            r="138" 
            fill="none" 
            stroke="#00f0ff" 
            strokeOpacity="0.25" 
            strokeWidth="1" 
          />
          <circle 
            cx="200" 
            cy="200" 
            r="126" 
            fill="none" 
            stroke="#00f0ff" 
            strokeOpacity="0.35" 
            strokeWidth="1.2" 
            strokeDasharray="2 6" 
          />

          {/* 5. Glowing Illuminated Symmetrical Nodes / Segments */}
          <g 
            className="animate-spin-slow" 
            style={{ transformOrigin: 'center', animationDuration: '45s' }}
          >
            {[0, 60, 120, 180, 240, 300].map((deg) => (
              <g key={deg} transform={`rotate(${deg} 200 200)`}>
                {/* Radial spoke */}
                <line 
                  x1="200" 
                  y1="90" 
                  x2="200" 
                  y2="105" 
                  stroke="#00f0ff" 
                  strokeOpacity="0.8" 
                  strokeWidth="2" 
                  filter="url(#hudGlowFilter)" 
                />
                {/* Accent bracket */}
                <path 
                  d="M 194 92 L 200 87 L 206 92" 
                  fill="none" 
                  stroke="#00f0ff" 
                  strokeWidth="1.2" 
                />
              </g>
            ))}
          </g>

          {/* 6. Inner Core Background & Translucent Circle */}
          <circle 
            cx="200" 
            cy="200" 
            r="92" 
            fill="url(#reactorCoreGlow)" 
            stroke="#00f0ff" 
            strokeOpacity={isListening || isSpeaking ? '0.9' : '0.6'} 
            strokeWidth="2" 
            filter="url(#hudGlowFilter)"
          />

          {/* Inner fine concentric ring */}
          <circle 
            cx="200" 
            cy="200" 
            r="82" 
            fill="none" 
            stroke="#38bdf8" 
            strokeOpacity="0.35" 
            strokeWidth="1" 
            strokeDasharray="14 6" 
          />

          {/* Subtle Cardinal Alignment Marks */}
          <line x1="200" y1="112" x2="200" y2="120" stroke="#00f0ff" strokeWidth="1.5" />
          <line x1="200" y1="280" x2="200" y2="288" stroke="#00f0ff" strokeWidth="1.5" />
          <line x1="112" y1="200" x2="120" y2="200" stroke="#00f0ff" strokeWidth="1.5" />
          <line x1="280" y1="200" x2="288" y2="200" stroke="#00f0ff" strokeWidth="1.5" />
        </svg>

        {/* Center of the Reactor: J.A.R.V.I.S and YOUR AI ASSISTANT */}
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none">
          <div className="flex flex-col items-center justify-center">
            {/* J.A.R.V.I.S */}
            <span 
              className={`font-orbitron font-extrabold tracking-[0.22em] text-white transition-all duration-300 ${
                isListening || isSpeaking
                  ? 'text-2xl sm:text-3xl text-cyan-100 drop-shadow-[0_0_18px_rgba(0,240,255,0.95)]'
                  : 'text-2xl sm:text-3xl text-cyan-50 drop-shadow-[0_0_12px_rgba(0,240,255,0.7)]'
              }`}
            >
              J.A.R.V.I.S
            </span>

            {/* Below: YOUR AI ASSISTANT */}
            <span className="font-orbitron text-[8px] sm:text-[9.5px] tracking-[0.32em] text-cyan-300 font-semibold uppercase mt-1 drop-shadow-[0_0_6px_rgba(0,240,255,0.5)]">
              YOUR AI ASSISTANT
            </span>

            {/* Small status indicator when active */}
            {(isListening || isSpeaking || isProcessing) && (
              <span className="text-[9px] font-mono tracking-widest text-cyan-400 mt-1.5 animate-pulse uppercase">
                {isListening ? '● AUDIO ACTIVE' : isSpeaking ? '● VOCALIZING' : '● PROCESSING'}
              </span>
            )}
          </div>
        </div>

      </div>
    </div>
  );
};
