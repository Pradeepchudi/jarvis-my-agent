import React from 'react';

interface HeaderProps {
  customDate?: string;
  customTime?: string;
}

export const Header: React.FC<HeaderProps> = ({
  customDate = 'Mon, Apr 28, 2025',
  customTime = '10:24 AM',
}) => {
  return (
    <header className="w-full flex items-center justify-between px-6 py-4 border-b border-cyan-500/20 bg-[#02070D]/90 backdrop-blur-sm z-30">
      {/* Top-Left: J.A.R.V.I.S Title & Subtitle */}
      <div className="flex flex-col">
        <h1 
          className="font-orbitron text-2xl md:text-3xl font-extrabold tracking-[0.25em] text-cyan-300 drop-shadow-[0_0_12px_rgba(0,240,255,0.7)]"
        >
          J.A.R.V.I.S
        </h1>
        <p className="font-orbitron text-[9px] md:text-[11px] tracking-[0.32em] text-cyan-200/70 font-semibold uppercase mt-0.5">
          JUST A RATHER VERY INTELLIGENT SYSTEM
        </p>
      </div>

      {/* Top-Right: Date & Time */}
      <div className="flex flex-col items-end">
        <span className="text-[11px] md:text-xs text-cyan-300/70 font-mono tracking-widest uppercase">
          {customDate}
        </span>
        <span className="font-orbitron text-2xl md:text-3xl font-bold text-cyan-50 drop-shadow-[0_0_12px_rgba(0,240,255,0.6)] tracking-wider mt-0.5">
          {customTime}
        </span>
      </div>
    </header>
  );
};
