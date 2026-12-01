import React from 'react';
import { Bot, CheckCircle2, Sparkles, X } from 'lucide-react';

interface CommandFeedbackHUDProps {
  lastCommand: string | null;
  spokenResponse: string | null;
  actionSummary: string | null;
  onDismiss: () => void;
}

export const CommandFeedbackHUD: React.FC<CommandFeedbackHUDProps> = ({
  lastCommand,
  spokenResponse,
  actionSummary,
  onDismiss,
}) => {
  if (!lastCommand && !spokenResponse) return null;

  return (
    <div className="absolute top-4 left-1/2 -translate-x-1/2 z-40 w-full max-w-xl px-4 pointer-events-auto transition-all duration-300">
      <div className="hud-panel-active rounded-xl p-3.5 border border-cyan-400/50 shadow-[0_0_25px_rgba(0,240,255,0.25)] flex items-start space-x-3 text-left">
        <div className="w-8 h-8 rounded-lg bg-cyan-500/20 border border-cyan-400/60 flex items-center justify-center text-cyan-300 shrink-0 shadow-[0_0_10px_rgba(0,240,255,0.5)]">
          <Bot className="w-4 h-4" />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between">
            <span className="font-orbitron text-[10px] tracking-widest text-cyan-400 font-bold uppercase flex items-center space-x-1.5">
              <Sparkles className="w-3 h-3 text-cyan-300" />
              <span>COMMAND EXECUTED</span>
            </span>
            <button
              onClick={onDismiss}
              className="text-cyan-400/60 hover:text-white transition-colors cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>

          {lastCommand && (
            <p className="font-mono text-xs text-cyan-200/90 mt-0.5 truncate">
              Directive: <span className="text-white font-semibold">"{lastCommand}"</span>
            </p>
          )}

          {spokenResponse && (
            <p className="font-rajdhani text-xs tracking-wide text-cyan-100 mt-1 leading-snug">
              JARVIS: "{spokenResponse}"
            </p>
          )}

          {actionSummary && (
            <div className="flex items-center space-x-1.5 text-[11px] font-mono text-emerald-300 mt-1.5 pt-1 border-t border-cyan-500/20">
              <CheckCircle2 className="w-3 h-3 text-emerald-400" />
              <span>UI Status & Actions Synchronized</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
