import React from 'react';
import { 
  Home, 
  MessageSquare, 
  Eye, 
  Folder, 
  Globe, 
  LayoutGrid, 
  ListTodo, 
  Settings 
} from 'lucide-react';
import { NavItem } from '../types';

interface LeftSidebarProps {
  activeTab: NavItem;
  onSelectTab: (tab: NavItem) => void;
}

export const LeftSidebar: React.FC<LeftSidebarProps> = ({
  activeTab,
  onSelectTab,
}) => {
  const navItems = [
    { id: 'home' as NavItem, label: 'Home', icon: Home },
    { id: 'chat' as NavItem, label: 'Chat', icon: MessageSquare },
    { id: 'vision' as NavItem, label: 'Vision', icon: Eye },
    { id: 'files' as NavItem, label: 'Files', icon: Folder },
    { id: 'browser' as NavItem, label: 'Browser', icon: Globe },
    { id: 'applications' as NavItem, label: 'Applications', icon: LayoutGrid },
    { id: 'tasks' as NavItem, label: 'Tasks', icon: ListTodo },
    { id: 'settings' as NavItem, label: 'Settings', icon: Settings },
  ];

  return (
    <aside className="w-[260px] h-full flex flex-col justify-between border-r border-cyan-500/20 bg-[#02070D]/80 backdrop-blur-md z-20 shrink-0">
      {/* Upper Navigation Section */}
      <div className="w-[259.33px] pt-3 pb-2 flex-1 flex flex-col">
        <nav className="flex flex-col space-y-1 px-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isSelected = activeTab === item.id;

            return (
              <button
                key={item.id}
                onClick={() => onSelectTab(item.id)}
                className={`relative flex items-center w-full px-3.5 py-2.5 rounded-sm transition-all duration-200 text-left font-rajdhani text-sm tracking-wider group ${
                  isSelected
                    ? 'bg-cyan-950/50 text-white font-semibold shadow-[0_0_15px_rgba(0,240,255,0.1)] border-l-[3px] border-cyan-400'
                    : 'bg-transparent text-cyan-200/60 hover:text-cyan-100 hover:bg-cyan-950/20 border-l-[3px] border-transparent'
                }`}
              >
                {/* Glow bar for selected */}
                {isSelected && (
                  <div className="absolute inset-y-0 left-0 w-[3px] bg-cyan-400 shadow-[0_0_8px_#00f0ff]" />
                )}

                <Icon
                  className={`w-4 h-4 mr-3 transition-colors shrink-0 ${
                    isSelected
                      ? 'text-cyan-300 drop-shadow-[0_0_6px_rgba(0,240,255,0.7)]'
                      : 'text-cyan-400/60 group-hover:text-cyan-300 group-hover:drop-shadow-[0_0_4px_rgba(0,240,255,0.4)]'
                  }`}
                />
                
                <span className="capitalize">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Lower Section: Divider, Quote with Helmet/AI Icon, and Bottom-Left Status */}
      <div className="p-4 pt-0">
        {/* Subtle horizontal divider */}
        <div className="w-full h-[1px] bg-gradient-to-r from-transparent via-cyan-500/25 to-transparent mb-4" />

        {/* Futuristic JARVIS Helmet / AI Icon & Quote */}
        <div className="flex flex-col items-center text-center mb-5 px-2">
          {/* Iron Man Helmet / Arc Core Icon */}
          <div className="w-9 h-9 mb-2 flex items-center justify-center relative">
            <div className="absolute inset-0 rounded-full bg-cyan-500/10 blur-sm animate-pulse" />
            <svg
              viewBox="0 0 24 24"
              className="w-7 h-7 text-cyan-400 relative drop-shadow-[0_0_6px_rgba(0,240,255,0.6)]"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              {/* Futuristic Stylized Helmet Contour */}
              <path d="M5 9C5 5.134 8.134 2 12 2s7 3.134 7 7v4c0 3-1.5 6-7 9-5.5-3-7-6-7-9V9z" />
              {/* Forehead Ridge */}
              <path d="M8 7h8" strokeWidth="1.2" />
              {/* Glowing Slanted Eye Slits */}
              <path d="M7.5 11l3 1" strokeWidth="2" className="text-cyan-200" />
              <path d="M16.5 11l-3 1" strokeWidth="2" className="text-cyan-200" />
              {/* Faceplate Jawlines */}
              <path d="M9 16h6" strokeWidth="1.2" />
              <path d="M10 18h4" strokeWidth="1.2" />
            </svg>
          </div>

          {/* Tony Stark Quote */}
          <blockquote className="italic font-rajdhani text-[12px] text-cyan-100/70 leading-snug tracking-wide font-light">
            “Sometimes<br />
            you gotta run<br />
            before you can walk.”
          </blockquote>
          <span className="font-rajdhani text-[11px] text-cyan-400/90 font-medium tracking-wider not-italic mt-1.5 block">
            – Tony Stark
          </span>
        </div>

        {/* At the very bottom-left status area: ● JARVIS Online | Ready */}
        <div className="w-full flex items-center justify-center space-x-2.5 py-2 px-2 bg-[#06111A]/60 border border-cyan-500/20 rounded-md">
          <div className="flex items-center space-x-1.5">
            {/* Green glowing status dot */}
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-400 shadow-[0_0_8px_#34d399]" />
            </span>
            <span className="font-rajdhani text-xs tracking-wider text-cyan-100 font-semibold">
              JARVIS Online
            </span>
          </div>

          {/* Vertical divider */}
          <div className="h-3 w-[1px] bg-cyan-500/40" />

          {/* Ready */}
          <span className="font-rajdhani text-xs tracking-widest text-cyan-300/80 font-medium uppercase">
            Ready
          </span>
        </div>
      </div>
    </aside>
  );
};
