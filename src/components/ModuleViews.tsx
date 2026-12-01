import React, { useState } from 'react';
import { 
  MessageSquare, 
  Eye, 
  Folder, 
  Globe, 
  LayoutGrid, 
  ListTodo, 
  Settings, 
  Play, 
  Search, 
  CheckSquare, 
  Square, 
  Plus, 
  Volume2, 
  ShieldAlert, 
  Scan, 
  RefreshCw, 
  ArrowLeft 
} from 'lucide-react';
import { NavItem, ActiveApplication } from '../types';

interface ModuleViewsProps {
  activeTab: NavItem;
  onBackToHome: () => void;
  onExecuteCommand: (command: string) => void;
  applications: ActiveApplication[];
}

export const ModuleViews: React.FC<ModuleViewsProps> = ({
  activeTab,
  onBackToHome,
  onExecuteCommand,
  applications,
}) => {
  // Chat state
  const [chatMessages, setChatMessages] = useState<Array<{ sender: 'jarvis' | 'user'; text: string; time: string }>>([
    { sender: 'jarvis', text: 'Good morning, Sir. All diagnostic systems are green.', time: '10:15 AM' },
    { sender: 'user', text: 'Analyze screen for telemetry discrepancies.', time: '10:22 AM' },
    { sender: 'jarvis', text: 'Screen analyzed. Optical character buffer verified with zero anomalies.', time: '10:22 AM' },
  ]);
  const [chatInput, setChatInput] = useState('');

  // Files state
  const [fileSearch, setFileSearch] = useState('');
  const filesList = [
    { name: 'resume.pdf', size: '245 KB', type: 'PDF Document', modified: 'Today, 10:20 AM' },
    { name: 'arc_reactor_v4.cad', size: '48.2 MB', type: 'Schematic CAD', modified: 'Yesterday' },
    { name: 'mark85_nanotech.sim', size: '1.2 GB', type: 'Simulation Data', modified: 'Apr 25, 2025' },
    { name: 'stark_industries_financials.xlsx', size: '3.4 MB', type: 'Spreadsheet', modified: 'Apr 20, 2025' },
    { name: 'flight_telemetry_malibu.log', size: '120 KB', type: 'System Log', modified: 'Apr 18, 2025' },
  ];

  // Tasks state
  const [tasks, setTasks] = useState([
    { id: 1, text: 'Calibrate repulsor damping actuators', completed: true },
    { id: 2, text: 'Inspect resume.pdf for Stark internship candidate', completed: true },
    { id: 3, text: 'Compile Mark 85 neural interface firmware', completed: false },
    { id: 4, text: 'Backup Jarvis neural weights to offsite cluster', completed: false },
  ]);
  const [newTaskText, setNewTaskText] = useState('');

  // Vision state
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<string | null>(null);

  const handleSendChat = (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    const msg = chatInput.trim();
    setChatMessages(prev => [...prev, { sender: 'user', text: msg, time: 'Now' }]);
    setChatInput('');
    onExecuteCommand(msg);
  };

  const handleAddTask = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTaskText.trim()) return;
    setTasks(prev => [...prev, { id: Date.now(), text: newTaskText.trim(), completed: false }]);
    setNewTaskText('');
  };

  const triggerScan = () => {
    setScanning(true);
    setScanResult(null);
    setTimeout(() => {
      setScanning(false);
      setScanResult('Optical scan completed. Resolution: 3840x2160 @ 120Hz. Primary focus: Visual Studio Code & Chrome tabs. No memory leaks detected.');
      onExecuteCommand('analyze screen');
    }, 1200);
  };

  return (
    <div className="w-full h-full flex flex-col p-5 overflow-y-auto">
      {/* Top Breadcrumb / Return to HUD Bar */}
      <div className="flex items-center justify-between pb-4 mb-4 border-b border-cyan-500/20">
        <div className="flex items-center space-x-3">
          <button
            onClick={onBackToHome}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded bg-cyan-950/40 hover:bg-cyan-900/60 border border-cyan-500/30 text-cyan-300 hover:text-white text-xs font-orbitron tracking-wider transition-all cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>RETURN TO HUD</span>
          </button>
          <span className="text-cyan-500/40">/</span>
          <h2 className="font-orbitron text-sm font-semibold tracking-widest text-cyan-200 uppercase">
            {activeTab} Interface
          </h2>
        </div>
        <span className="text-[11px] font-mono text-cyan-400/60 uppercase">
          SEC-LEVEL: ALPHA-1
        </span>
      </div>

      {/* VIEW: CHAT */}
      {activeTab === 'chat' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <div className="flex-1 space-y-3 p-4 rounded-xl bg-[#06111A]/80 border border-cyan-500/20 overflow-y-auto max-h-[420px]">
            {chatMessages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div className="flex items-center space-x-2 mb-1">
                  <span className="font-orbitron text-[10px] tracking-wider text-cyan-400 font-semibold uppercase">
                    {msg.sender === 'jarvis' ? 'J.A.R.V.I.S' : 'TONY STARK'}
                  </span>
                  <span className="text-[10px] text-cyan-200/40 font-mono">{msg.time}</span>
                </div>
                <div
                  className={`p-3 rounded-xl max-w-[85%] text-sm font-rajdhani tracking-wide ${
                    msg.sender === 'user'
                      ? 'bg-cyan-950/70 border border-cyan-400/40 text-white'
                      : 'bg-[#040d16] border border-cyan-500/20 text-cyan-100 shadow-[0_0_10px_rgba(0,240,255,0.06)]'
                  }`}
                >
                  {msg.text}
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={handleSendChat} className="flex space-x-2">
            <input
              type="text"
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Ask JARVIS anything..."
              className="flex-1 bg-[#06111A]/90 border border-cyan-500/30 rounded-xl px-4 py-2.5 text-sm text-cyan-100 focus:outline-none focus:border-cyan-400 font-rajdhani tracking-wider"
            />
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-cyan-500/20 hover:bg-cyan-500/35 border border-cyan-400/40 text-cyan-200 font-orbitron text-xs tracking-wider cursor-pointer transition-all"
            >
              TRANSMIT
            </button>
          </form>
        </div>
      )}

      {/* VIEW: VISION */}
      {activeTab === 'vision' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <div className="hud-panel rounded-xl p-6 relative overflow-hidden flex flex-col items-center justify-center min-h-[320px] text-center border border-cyan-500/30">
            {/* Holographic scanning effect */}
            {scanning && (
              <div className="absolute inset-0 bg-gradient-to-b from-cyan-400/0 via-cyan-400/20 to-cyan-400/0 animate-pulse pointer-events-none" />
            )}

            <div className="w-16 h-16 rounded-full border-2 border-cyan-400/60 flex items-center justify-center mb-4 relative shadow-[0_0_20px_rgba(0,240,255,0.3)]">
              <Eye className={`w-8 h-8 text-cyan-300 ${scanning ? 'animate-spin' : ''}`} />
            </div>

            <h3 className="font-orbitron text-base font-bold text-cyan-200 tracking-wider mb-2">
              OPTICAL DISPLAY BUFFER ANALYSIS
            </h3>
            <p className="text-xs font-rajdhani text-cyan-200/60 max-w-md mb-6 leading-relaxed">
              Real-time screen visual telemetry analyzer. Evaluates active UI frame buffers, OCR diagnostics, and layout geometry.
            </p>

            <button
              onClick={triggerScan}
              disabled={scanning}
              className="flex items-center space-x-2 px-6 py-2.5 rounded-xl bg-cyan-500/25 hover:bg-cyan-500/40 border border-cyan-400/60 text-white font-orbitron text-xs tracking-widest cursor-pointer transition-all shadow-[0_0_15px_rgba(0,240,255,0.3)] disabled:opacity-50"
            >
              <Scan className="w-4 h-4" />
              <span>{scanning ? 'SCANNING DISPLAY...' : 'INITIATE SCREEN SCAN'}</span>
            </button>

            {scanResult && (
              <div className="mt-6 p-4 rounded-lg bg-cyan-950/40 border border-cyan-400/40 text-left w-full text-xs font-mono text-cyan-100 leading-relaxed animate-in fade-in">
                <span className="text-cyan-300 font-bold">TELEMETRY SCAN RESULT:</span>
                <p className="mt-1">{scanResult}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* VIEW: FILES */}
      {activeTab === 'files' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <div className="flex items-center justify-between bg-[#06111A]/80 p-3 rounded-xl border border-cyan-500/20">
            <div className="flex items-center space-x-2 flex-1 max-w-md">
              <Search className="w-4 h-4 text-cyan-400" />
              <input
                type="text"
                value={fileSearch}
                onChange={(e) => setFileSearch(e.target.value)}
                placeholder="Search encrypted files (e.g. resume.pdf)..."
                className="w-full bg-transparent text-sm text-cyan-100 placeholder-cyan-200/40 focus:outline-none font-rajdhani"
              />
            </div>
            <span className="text-xs font-mono text-cyan-400/60">5 DOCUMENTS FOUND</span>
          </div>

          <div className="hud-panel rounded-xl overflow-hidden">
            <div className="divide-y divide-cyan-500/15">
              {filesList
                .filter(f => f.name.toLowerCase().includes(fileSearch.toLowerCase()))
                .map((file, idx) => (
                  <div 
                    key={idx} 
                    onClick={() => onExecuteCommand(`search file ${file.name}`)}
                    className="p-3.5 flex items-center justify-between hover:bg-cyan-950/30 transition-all cursor-pointer group"
                  >
                    <div className="flex items-center space-x-3 truncate">
                      <Folder className="w-4 h-4 text-cyan-400 group-hover:text-cyan-200" />
                      <div className="truncate">
                        <p className="text-sm font-rajdhani font-semibold text-cyan-100 group-hover:text-white truncate">
                          {file.name}
                        </p>
                        <p className="text-[11px] font-mono text-cyan-400/60">{file.type}</p>
                      </div>
                    </div>
                    <div className="text-right shrink-0">
                      <p className="text-xs font-mono text-cyan-300">{file.size}</p>
                      <p className="text-[10px] font-mono text-cyan-200/40">{file.modified}</p>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}

      {/* VIEW: BROWSER */}
      {activeTab === 'browser' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <div className="hud-panel rounded-xl p-5 space-y-4">
            <div className="flex items-center space-x-3">
              <Globe className="w-5 h-5 text-cyan-400" />
              <h3 className="font-orbitron text-sm font-semibold tracking-wider text-cyan-200">
                BROWSER TELEMETRY & CONTROLS
              </h3>
            </div>
            <div className="flex space-x-2">
              <input
                type="text"
                defaultValue="https://starkindustries.internal/quantum-grid"
                className="flex-1 bg-[#040d16] border border-cyan-500/30 rounded-lg px-3 py-2 text-xs font-mono text-cyan-100"
              />
              <button 
                onClick={() => onExecuteCommand('open Chrome')}
                className="px-4 py-2 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/40 border border-cyan-400/50 text-cyan-100 font-orbitron text-xs cursor-pointer"
              >
                OPEN IN CHROME
              </button>
            </div>
            <div className="p-4 rounded-lg bg-[#040d16]/80 border border-cyan-500/20 text-xs font-mono text-cyan-200/70 space-y-1">
              <p>Active Browser: Google Chrome (x64 Windows)</p>
              <p>Network latency: 14ms | TLS 1.3 Encryption Verified</p>
              <p>Subsystem: Chromium V8 JIT Engine Ready</p>
            </div>
          </div>
        </div>
      )}

      {/* VIEW: APPLICATIONS */}
      {activeTab === 'applications' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <div className="hud-panel rounded-xl p-4">
            <h3 className="font-orbitron text-sm font-semibold tracking-wider text-cyan-200 mb-4 flex items-center justify-between">
              <span>ACTIVE SYSTEM PROCESSES</span>
              <span className="text-xs font-mono text-cyan-400/60">4 ONLINE</span>
            </h3>

            <div className="space-y-2">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="flex items-center justify-between p-3 rounded-lg bg-[#040e18] border border-cyan-500/20 hover:border-cyan-400/40"
                >
                  <div className="flex items-center space-x-3">
                    <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_6px_#34d399]" />
                    <span className="font-rajdhani text-sm font-medium text-cyan-100">{app.name}</span>
                  </div>
                  <div className="flex items-center space-x-4 text-xs font-mono">
                    <span className="text-cyan-300">CPU: {app.cpuUsage}</span>
                    <span className="text-cyan-400/70">RAM: {app.memoryUsage}</span>
                    <button
                      onClick={() => onExecuteCommand(`close ${app.name}`)}
                      className="px-2.5 py-1 rounded bg-red-950/40 hover:bg-red-900/60 border border-red-500/40 text-red-300 font-orbitron text-[10px] cursor-pointer"
                    >
                      KILL
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* VIEW: TASKS */}
      {activeTab === 'tasks' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <form onSubmit={handleAddTask} className="flex space-x-2">
            <input
              type="text"
              value={newTaskText}
              onChange={(e) => setNewTaskText(e.target.value)}
              placeholder="Assign new task to JARVIS..."
              className="flex-1 bg-[#06111A]/90 border border-cyan-500/30 rounded-xl px-4 py-2.5 text-sm text-cyan-100 focus:outline-none focus:border-cyan-400 font-rajdhani tracking-wider"
            />
            <button
              type="submit"
              className="flex items-center space-x-1.5 px-4 py-2.5 rounded-xl bg-cyan-500/25 hover:bg-cyan-500/40 border border-cyan-400/50 text-cyan-100 font-orbitron text-xs cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>ADD TASK</span>
            </button>
          </form>

          <div className="hud-panel rounded-xl overflow-hidden p-2">
            <div className="space-y-1">
              {tasks.map(task => (
                <div
                  key={task.id}
                  onClick={() => setTasks(tasks.map(t => t.id === task.id ? { ...t, completed: !t.completed } : t))}
                  className="flex items-center space-x-3 p-3 rounded-lg hover:bg-cyan-950/30 cursor-pointer transition-all"
                >
                  {task.completed ? (
                    <CheckSquare className="w-4 h-4 text-emerald-400 shrink-0" />
                  ) : (
                    <Square className="w-4 h-4 text-cyan-400/60 shrink-0" />
                  )}
                  <span className={`text-sm font-rajdhani tracking-wide ${task.completed ? 'line-through text-cyan-200/40' : 'text-cyan-100'}`}>
                    {task.text}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* VIEW: SETTINGS */}
      {activeTab === 'settings' && (
        <div className="flex-1 flex flex-col space-y-4 max-w-3xl mx-auto w-full">
          <div className="hud-panel rounded-xl p-5 space-y-5">
            <h3 className="font-orbitron text-sm font-semibold tracking-wider text-cyan-200">
              JARVIS CONFIGURATION & VOCAL TUNING
            </h3>

            <div className="space-y-4 text-sm font-rajdhani">
              <div className="flex items-center justify-between border-b border-cyan-500/15 pb-3">
                <div>
                  <p className="font-semibold text-cyan-100">Speech Synthesis Feedback</p>
                  <p className="text-xs text-cyan-200/60 font-mono">Vocalizes system responses via British AI voice</p>
                </div>
                <span className="text-xs font-mono text-emerald-400 font-bold">ENABLED</span>
              </div>

              <div className="flex items-center justify-between border-b border-cyan-500/15 pb-3">
                <div>
                  <p className="font-semibold text-cyan-100">Spacebar Push-to-Talk Shortcut</p>
                  <p className="text-xs text-cyan-200/60 font-mono">Press Space key anytime to speak commands</p>
                </div>
                <span className="text-xs font-mono text-emerald-400 font-bold">ACTIVE</span>
              </div>

              <div className="flex items-center justify-between border-b border-cyan-500/15 pb-3">
                <div>
                  <p className="font-semibold text-cyan-100">Arc Reactor HUD Glow Intensity</p>
                  <p className="text-xs text-cyan-200/60 font-mono">Dynamic electric cyan photon emissions</p>
                </div>
                <span className="text-xs font-mono text-cyan-300">HIGH (NOMINAL)</span>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <p className="font-semibold text-cyan-100">Core Telemetry Architecture</p>
                  <p className="text-xs text-cyan-200/60 font-mono">Stark Industries OS v1.0.4.82</p>
                </div>
                <span className="text-xs font-mono text-cyan-400/80">BUILD 2025.04.28</span>
              </div>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
