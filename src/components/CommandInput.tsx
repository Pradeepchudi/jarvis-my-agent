import React, { useState } from 'react';
import { ArrowRight, CornerDownLeft } from 'lucide-react';

interface CommandInputProps {
  onSendCommand: (command: string) => void;
  disabled?: boolean;
}

export const CommandInput: React.FC<CommandInputProps> = ({
  onSendCommand,
  disabled = false,
}) => {
  const [inputVal, setInputVal] = useState('');

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = inputVal.trim();
    if (!trimmed || disabled) return;
    onSendCommand(trimmed);
    setInputVal('');
  };

  return (
    <div className="w-full max-w-[580px] px-4">
      <form
        onSubmit={handleSubmit}
        className="relative flex items-center w-full rounded-2xl bg-[#06111A]/80 backdrop-blur-md border border-cyan-500/30 focus-within:border-cyan-400 focus-within:shadow-[0_0_18px_rgba(0,240,255,0.25)] transition-all duration-300 px-4 py-2.5"
      >
        {/* Input Field */}
        <input
          type="text"
          value={inputVal}
          onChange={(e) => setInputVal(e.target.value)}
          disabled={disabled}
          placeholder="Type your command here..."
          className="w-full bg-transparent text-cyan-100 placeholder-cyan-200/40 text-sm font-rajdhani tracking-wider focus:outline-none pr-3 disabled:opacity-50"
        />

        {/* Send Arrow Button on Right */}
        <button
          type="submit"
          disabled={!inputVal.trim() || disabled}
          aria-label="Send command"
          className="w-8 h-8 rounded-xl flex items-center justify-center text-cyan-400 hover:text-white bg-cyan-950/40 hover:bg-cyan-500/30 border border-cyan-500/25 hover:border-cyan-400/60 disabled:opacity-30 disabled:pointer-events-none transition-all duration-200 cursor-pointer shrink-0 shadow-[0_0_8px_rgba(0,240,255,0.15)]"
        >
          <ArrowRight className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};
