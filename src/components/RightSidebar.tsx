import React from 'react';
import { 
  Lightbulb, 
  Code2, 
  Globe, 
  Folder, 
  Music, 
  CheckCircle2, 
  FileText, 
  Monitor, 
  Sparkles 
} from 'lucide-react';
import { SystemStatusData, ActiveApplication, ActivityItem } from '../types';

interface RightSidebarProps {
  systemStatus: SystemStatusData;
  applications: ActiveApplication[];
  activities: ActivityItem[];
  onAppClick?: (app: ActiveApplication) => void;
}

export const RightSidebar: React.FC<RightSidebarProps> = ({
  systemStatus,
  applications,
  activities,
  onAppClick,
}) => {
  // Render application icon
  const renderAppIcon = (type: string) => {
    switch (type) {
      case 'vscode':
        return (
          <div className="w-6 h-6 rounded bg-[#007acc]/20 border border-[#007acc]/40 flex items-center justify-center text-[#38bdf8]">
            <Code2 className="w-3.5 h-3.5" />
          </div>
        );
      case 'chrome':
        return (
          <div className="w-6 h-6 rounded bg-[#ea4335]/15 border border-[#4285f4]/40 flex items-center justify-center text-[#60a5fa]">
            <Globe className="w-3.5 h-3.5" />
          </div>
        );
      case 'explorer':
        return (
          <div className="w-6 h-6 rounded bg-[#f59e0b]/20 border border-[#f59e0b]/40 flex items-center justify-center text-[#fbbf24]">
            <Folder className="w-3.5 h-3.5" />
          </div>
        );
      case 'spotify':
        return (
          <div className="w-6 h-6 rounded bg-[#1db954]/20 border border-[#1db954]/40 flex items-center justify-center text-[#22c55e]">
            <Music className="w-3.5 h-3.5" />
          </div>
        );
      default:
        return (
          <div className="w-6 h-6 rounded bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center text-cyan-300">
            <Sparkles className="w-3.5 h-3.5" />
          </div>
        );
    }
  };

  // Render activity icon
  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'screen':
        return <Monitor className="w-3 h-3 text-cyan-400 shrink-0" />;
      case 'file':
        return <FileText className="w-3 h-3 text-amber-400 shrink-0" />;
      case 'app':
        return <Globe className="w-3 h-3 text-blue-400 shrink-0" />;
      default:
        return <CheckCircle2 className="w-3 h-3 text-emerald-400 shrink-0" />;
    }
  };

  return (
    <aside className="w-[330px] h-full flex flex-col space-y-3.5 p-4 border-l border-cyan-500/20 bg-[#02070D]/80 backdrop-blur-md z-20 shrink-0 overflow-y-auto">
      
      {/* 1. SYSTEM STATUS PANEL */}
      <section className="hud-panel rounded-xl p-3.5 flex flex-col space-y-2.5">
        <h2 className="font-orbitron text-xs font-semibold tracking-wider text-cyan-300 flex items-center justify-between">
          <span>System Status</span>
          <span className="text-[10px] text-cyan-400/60 font-mono">NOMINAL</span>
        </h2>

        {/* CPU */}
        <div className="flex flex-col space-y-1">
          <div className="flex justify-between text-xs font-rajdhani text-cyan-100">
            <span className="tracking-wide">CPU</span>
            <span className="font-mono text-cyan-300">{Math.round(systemStatus.cpu)}%</span>
          </div>
          <div className="w-full h-1.5 bg-[#06111A] border border-cyan-500/30 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-cyan-600 to-cyan-400 rounded-full transition-all duration-500 shadow-[0_0_8px_#00f0ff]"
              style={{ width: `${Math.min(100, Math.max(2, systemStatus.cpu))}%` }}
            />
          </div>
        </div>

        {/* Memory */}
        <div className="flex flex-col space-y-1">
          <div className="flex justify-between text-xs font-rajdhani text-cyan-100">
            <span className="tracking-wide">Memory</span>
            <span className="font-mono text-cyan-300">{Math.round(systemStatus.memory)}%</span>
          </div>
          <div className="w-full h-1.5 bg-[#06111A] border border-cyan-500/30 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-cyan-600 to-cyan-400 rounded-full transition-all duration-500 shadow-[0_0_8px_#00f0ff]"
              style={{ width: `${Math.min(100, Math.max(2, systemStatus.memory))}%` }}
            />
          </div>
        </div>

        {/* Disk */}
        <div className="flex flex-col space-y-1">
          <div className="flex justify-between text-xs font-rajdhani text-cyan-100">
            <span className="tracking-wide">Disk</span>
            <span className="font-mono text-cyan-300">{Math.round(systemStatus.disk)}%</span>
          </div>
          <div className="w-full h-1.5 bg-[#06111A] border border-cyan-500/30 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-cyan-600 to-cyan-400 rounded-full transition-all duration-500 shadow-[0_0_8px_#00f0ff]"
              style={{ width: `${Math.min(100, Math.max(2, systemStatus.disk))}%` }}
            />
          </div>
        </div>

        {/* Network */}
        <div className="flex flex-col space-y-1 pt-0.5">
          <div className="flex justify-between text-xs font-rajdhani text-cyan-100">
            <span className="tracking-wide">Network</span>
            <span className="font-mono text-cyan-300">{systemStatus.network.toFixed(1)} Mbps</span>
          </div>
          {/* Small cyan network sparkline waveform */}
          <div className="w-full h-6 flex items-end justify-between px-1 pt-1 bg-[#040c14] rounded border border-cyan-500/20">
            {systemStatus.networkHistory.map((val, idx) => (
              <div 
                key={idx}
                className="w-1 bg-cyan-400/80 rounded-t-sm shadow-[0_0_4px_rgba(0,240,255,0.6)] transition-all duration-300"
                style={{ height: `${Math.max(15, Math.min(100, (val / 40) * 100))}%` }}
              />
            ))}
          </div>
        </div>
      </section>

      {/* 2. ACTIVE APPLICATIONS PANEL */}
      <section className="hud-panel rounded-xl p-3.5 flex flex-col space-y-2">
        <h2 className="font-orbitron text-xs font-semibold tracking-wider text-cyan-300 flex items-center justify-between">
          <span>Active Applications</span>
          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
        </h2>

        <div className="flex flex-col space-y-1.5">
          {applications.map((app) => (
            <div
              key={app.id}
              onClick={() => onAppClick?.(app)}
              className="flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-[#040e18]/60 hover:bg-[#081b2c]/80 border border-cyan-500/15 hover:border-cyan-400/40 transition-all cursor-pointer group"
            >
              <div className="flex items-center space-x-2.5 truncate">
                {renderAppIcon(app.type)}
                <span className="font-rajdhani text-xs tracking-wide text-cyan-100 group-hover:text-white truncate">
                  {app.name}
                </span>
              </div>
              <span className="text-[10px] font-mono text-cyan-400/60 uppercase shrink-0">
                {app.status}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* 3. RECENT ACTIVITY PANEL */}
      <section className="hud-panel rounded-xl p-3.5 flex flex-col space-y-2">
        <h2 className="font-orbitron text-xs font-semibold tracking-wider text-cyan-300">
          Recent Activity
        </h2>

        <div className="flex flex-col space-y-2">
          {activities.slice(0, 4).map((item) => (
            <div
              key={item.id}
              className="flex items-start space-x-2 text-[11px] font-mono text-cyan-200/80 leading-tight"
            >
              <span className="text-cyan-400/70 shrink-0 font-medium">{item.time}</span>
              <span className="text-cyan-500/30">|</span>
              <div className="flex items-center space-x-1.5 truncate">
                {getActivityIcon(item.type)}
                <span className="truncate text-cyan-100/90">{item.text}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 4. BOTTOM INFORMATION PANEL */}
      <section className="hud-panel rounded-xl p-4 flex flex-col items-center justify-center text-center space-y-2 mt-auto">
        <div className="w-8 h-8 rounded-full bg-cyan-500/10 border border-cyan-400/30 flex items-center justify-center shadow-[0_0_12px_rgba(0,240,255,0.25)]">
          <Lightbulb className="w-4 h-4 text-cyan-300 drop-shadow-[0_0_6px_rgba(0,240,255,0.8)]" />
        </div>
        <div className="flex flex-col">
          <p className="font-orbitron text-xs font-medium tracking-wider text-cyan-100">
            Smarter Tools.
          </p>
          <p className="font-orbitron text-xs font-medium tracking-wider text-cyan-300">
            A More Productive You.
          </p>
        </div>
      </section>
      
    </aside>
  );
};
