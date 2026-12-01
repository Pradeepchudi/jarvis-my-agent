import React from 'react';
import { Activity } from 'lucide-react';

interface BottomStatusBarProps {
  lastActionNotice?: string;
}

export const BottomStatusBar: React.FC<BottomStatusBarProps> = ({ lastActionNotice }) => {
  return (
    <footer className="w-full h-8 px-6 flex items-center justify-between border-t border-cyan-500/15 bg-[#02070D]/90 backdrop-blur-sm z-20 text-xs font-rajdhani select-none">
      {/* Left side: subtle status telemetry or active action */}
      <div className="flex items-center space-x-3 text-cyan-200/50">
        <span className="font-mono text-[11px] text-cyan-400/70">
          SYS.CORE: ONLINE
        </span>
        {lastActionNotice && (
          <>
            <span className="text-cyan-500/30">|</span>
            <span className="text-cyan-300/80 truncate max-w-[280px] text-[11px]">
              {lastActionNotice}
            </span>
          </>
        )}
      </div>

      {/* Bottom-right: [cyan waveform icon] Press Space to speak | JARVIS v1.0 */}
      <div className="flex items-center space-x-2.5 text-cyan-200/80 ml-auto">
        {/* Cyan waveform icon */}
        <div className="flex items-center justify-center text-cyan-400">
          <Activity className="w-3.5 h-3.5 drop-shadow-[0_0_6px_rgba(0,240,255,0.7)]" />
        </div>

        {/* Text */}
        <span className="tracking-wider text-[12px] text-cyan-200/75">
          Press Space to speak
        </span>

        {/* Divider */}
        <span className="text-cyan-500/40 text-[11px]">|</span>

        {/* JARVIS v1.0 */}
        <span className="font-orbitron text-[11px] font-semibold text-cyan-300 tracking-wider">
          JARVIS v1.0
        </span>
      </div>
    </footer>
  );
};
