import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Header } from './components/Header';
import { LeftSidebar } from './components/LeftSidebar';
import { RightSidebar } from './components/RightSidebar';
import { CentralReactorHUD } from './components/CentralReactorHUD';
import { VoiceWaveform } from './components/VoiceWaveform';
import { CommandInput } from './components/CommandInput';
import { BottomStatusBar } from './components/BottomStatusBar';
import { ModuleViews } from './components/ModuleViews';
import { CommandFeedbackHUD } from './components/CommandFeedbackHUD';
import type { ActiveApplication, ActivityItem, JarvisVoiceState, NavItem, SystemStatusData } from './types';

const bars = [26, 42, 18, 54, 35, 70, 48, 90, 55, 62, 40, 76];

type BackendStatus = {
  online?: boolean;
  voice_running?: boolean;
  model_loading?: boolean;
  whisper_ready?: boolean;
  whisper_status?: 'loading' | 'ready' | 'error';
  whisper_error?: string;
  ollama_status?: 'unknown' | 'online' | 'error';
  ollama_error?: string;
  model?: string;
  state?: 'STANDBY' | 'LISTENING' | 'PROCESSING' | 'THINKING' | 'SPEAKING' | 'ERROR' | string;
  last_command?: string;
  last_reply?: string;
  user_name?: string;
  cpu?: number;
  memory?: number;
  disk?: number;
  network?: number;
  error?: string;
};

type JarvisEvent = {
  event?: string;
  text?: string;
  message?: string;
  status?: BackendStatus;
};

async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 120000);
  try {
    const response = await fetch(path, {
      ...options,
      signal: controller.signal,
      cache: 'no-store',
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(options.headers || {}),
      },
    });
    const raw = await response.text();
    let data: unknown = {};
    try { data = raw ? JSON.parse(raw) : {}; } catch { throw new Error(`Invalid backend response (HTTP ${response.status})`); }
    if (!response.ok) {
      const obj = data as { error?: string; message?: string; details?: string };
      throw new Error(obj.error || obj.message || obj.details || `Backend HTTP ${response.status}`);
    }
    return data as T;
  } finally {
    window.clearTimeout(timeout);
  }
}

const initialSystem: SystemStatusData = {
  cpu: 0,
  memory: 0,
  disk: 0,
  network: 0,
  networkHistory: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
};

const initialApps: ActiveApplication[] = [
  { id: 'vscode', name: 'Visual Studio Code', type: 'vscode', status: 'Running', cpuUsage: '--', memoryUsage: '--' },
  { id: 'chrome', name: 'Google Chrome', type: 'chrome', status: 'Running', cpuUsage: '--', memoryUsage: '--' },
  { id: 'explorer', name: 'Windows Explorer', type: 'explorer', status: 'Running', cpuUsage: '--', memoryUsage: '--' },
  { id: 'spotify', name: 'Spotify', type: 'spotify', status: 'Running', cpuUsage: '--', memoryUsage: '--' },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<NavItem>('home');
  const [backend, setBackend] = useState<BackendStatus | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [voiceState, setVoiceState] = useState<JarvisVoiceState>('idle');
  const [commandText, setCommandText] = useState('');
  const [userText, setUserText] = useState('');
  const [reply, setReply] = useState('');
  const [statusText, setStatusText] = useState('CONNECTING TO JARVIS...');
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ command: string; response: string; action: string } | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatusData>(initialSystem);
  const [applications, setApplications] = useState<ActiveApplication[]>(initialApps);
  const [activities, setActivities] = useState<ActivityItem[]>([]);
  const eventSourceRef = useRef<EventSource | null>(null);

  const syncBackend = useCallback(async () => {
    try {
      const data = await api<BackendStatus>('/api/status');
      setBackend(data);
      setBackendOnline(Boolean(data.online));
      if (data.state === 'SPEAKING') setVoiceState('speaking');
      else if (data.state === 'THINKING' || data.state === 'PROCESSING') setVoiceState('processing');
      else if (data.state === 'LISTENING' && data.voice_running) setVoiceState('listening');
      else setVoiceState('idle');
      setStatusText(data.state || (data.voice_running ? 'LISTENING' : 'STANDBY'));
      if (typeof data.cpu === 'number' || typeof data.memory === 'number' || typeof data.disk === 'number' || typeof data.network === 'number') {
        setSystemStatus((prev) => ({ ...prev, cpu: data.cpu ?? prev.cpu, memory: data.memory ?? prev.memory, disk: data.disk ?? prev.disk, network: data.network ?? prev.network, networkHistory: [...prev.networkHistory.slice(1), data.network ?? prev.network] }));
      }
      if (data.last_command) setUserText(data.last_command);
      if (data.last_reply) setReply(data.last_reply);
    } catch (error) {
      setBackend(null);
      setBackendOnline(false);
      setVoiceState('idle');
      setStatusText(error instanceof Error ? `BACKEND OFFLINE: ${error.message}` : 'BACKEND OFFLINE');
    }
  }, []);

  useEffect(() => {
    void syncBackend();
    const poll = window.setInterval(() => void syncBackend(), 2000);
    const clockTimer = window.setInterval(() => {}, 1000);

    const source = new EventSource('/api/events');
    eventSourceRef.current = source;
    source.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as JarvisEvent;
        if (data.status) {
          setBackend(data.status);
          setBackendOnline(Boolean(data.status.online));
        }
        if (data.event === 'voice_state') {
          const state = data.status?.state || data.message || 'STANDBY';
          setStatusText(state);
          if (state === 'LISTENING') setVoiceState('listening');
          else if (state === 'PROCESSING' || state === 'THINKING') setVoiceState('processing');
          else if (state === 'SPEAKING') setVoiceState('speaking');
          else setVoiceState('idle');
        } else if (data.event === 'wake_word') {
          setStatusText('LISTENING');
          setVoiceState('listening');
        } else if (data.event === 'command' && data.text) {
          setUserText(data.text);
          setStatusText('THINKING');
          setVoiceState('processing');
        } else if (data.event === 'speech' && data.text) {
          setReply(data.text);
          setStatusText('SPEAKING');
          setVoiceState('speaking');
          setFeedback((prev) => prev ? { ...prev, response: data.text || prev.response } : null);
        } else if (data.event === 'error' && data.message) {
          setReply(data.message);
          setStatusText(`ERROR: ${data.message}`);
          setVoiceState('idle');
        }
      } catch {
        // Ignore SSE keep-alive comments and malformed messages.
      }
    };
    source.onerror = () => {
      // Polling remains authoritative and will recover connectivity.
    };

    return () => {
      window.clearInterval(poll);
      window.clearInterval(clockTimer);
      source.close();
      eventSourceRef.current = null;
    };
  }, [syncBackend]);

  const executeCommand = useCallback(async (rawText: string) => {
    const clean = rawText.trim();
    if (!clean || busy) return;
    if (!backendOnline) {
      setReply('Backend is offline. Start server.py first.');
      setStatusText('BACKEND OFFLINE');
      return;
    }

    setBusy(true);
    setUserText(clean);
    setReply('');
    setVoiceState('processing');
    setStatusText('THINKING');
    setFeedback({ command: clean, response: 'Processing command...', action: 'Backend command execution' });

    try {
      const data = await api<{ reply?: string }>('/api/command', {
        method: 'POST',
        body: JSON.stringify({ command: clean }),
      });
      const answer = data.reply || 'Command completed.';
      setReply(answer);
      setFeedback({ command: clean, response: answer, action: 'Command completed' });
      setCommandText('');
      setActivities((prev) => [
        { id: String(Date.now()), time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }), text: answer.slice(0, 70), type: 'command' },
        ...prev.slice(0, 5),
      ]);
      await syncBackend();
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Command failed';
      setReply(message);
      setFeedback({ command: clean, response: message, action: 'Command failed' });
      setStatusText('ERROR');
      setVoiceState('idle');
    } finally {
      setBusy(false);
    }
  }, [backendOnline, busy, syncBackend]);

  const toggleVoice = useCallback(async () => {
    if (!backendOnline || busy) return;
    const shouldStart = !Boolean(backend?.voice_running);
    setBusy(true);
    setStatusText(shouldStart ? 'STARTING VOICE...' : 'STOPPING VOICE...');
    try {
      const data = await api<{ status?: BackendStatus }>(shouldStart ? '/api/voice/start' : '/api/voice/stop', { method: 'POST' });
      const next = data.status || null;
      setBackend(next);
      setVoiceState(next?.voice_running ? 'listening' : 'idle');
      setStatusText(next?.voice_running ? 'LISTENING FOR HEY JARVIS' : 'STANDBY');
    } catch (error) {
      setStatusText(error instanceof Error ? `VOICE ERROR: ${error.message}` : 'VOICE ERROR');
      setVoiceState('idle');
      await syncBackend();
    } finally {
      setBusy(false);
    }
  }, [backend?.voice_running, backendOnline, busy, syncBackend]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) return;
      if (event.code === 'Space') {
        event.preventDefault();
        void toggleVoice();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [toggleVoice]);

  const activeMode = useMemo<JarvisVoiceState>(() => voiceState, [voiceState]);
  const currentDate = new Date().toLocaleDateString([], { weekday: 'short', month: 'short', day: '2-digit', year: 'numeric' });
  const currentTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  const systemCards = [
    { title: 'BACKEND SERVER', status: backendOnline ? 'ONLINE' : 'OFFLINE', detail: backendOnline ? 'Flask API connected' : 'Start python server.py', online: backendOnline },
    { title: 'VOICE ENGINE', status: backend?.voice_running ? 'LISTENING' : 'STANDBY', detail: backend?.voice_running ? 'Microphone active' : 'Microphone idle', online: backendOnline },
    { title: 'WHISPER ASR', status: backend?.whisper_status === 'ready' ? 'ONLINE' : backend?.whisper_status === 'error' ? 'ERROR' : 'LOADING', detail: backend?.whisper_error || (backend?.whisper_status === 'ready' ? 'Audio transcription ready' : 'Loading Whisper model'), online: Boolean(backend?.whisper_ready) },
    { title: 'OLLAMA NEURAL CORE', status: backend?.ollama_status === 'online' ? 'ONLINE' : backend?.ollama_status === 'error' ? 'ERROR' : 'UNKNOWN', detail: backend?.ollama_error || backend?.model || 'qwen3:8b', online: backend?.ollama_status === 'online' },
  ];

  return (
    <div className="w-screen h-screen bg-[#02070D] text-[#e0f7ff] flex flex-col overflow-hidden relative font-rajdhani select-none">
      <div className="absolute inset-0 pointer-events-none opacity-25 z-0" style={{ backgroundImage: 'radial-gradient(circle at 50% 50%, rgba(0, 240, 255, 0.08) 0%, rgba(2, 7, 13, 0) 65%), linear-gradient(rgba(0, 240, 255, 0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(0, 240, 255, 0.03) 1px, transparent 1px)', backgroundSize: '100% 100%, 40px 40px, 40px 40px' }} />
      <Header customDate={currentDate} customTime={currentTime} />
      <div className="flex-1 flex min-h-0 relative z-10">
        <LeftSidebar activeTab={activeTab} onSelectTab={setActiveTab} />
        <main className="flex-1 flex flex-col justify-between items-center py-5 px-4 overflow-y-auto relative">
          <CommandFeedbackHUD lastCommand={feedback?.command || null} spokenResponse={feedback?.response || null} actionSummary={feedback?.action || null} onDismiss={() => setFeedback(null)} />
          {activeTab === 'home' ? (
            <div className="w-full h-full flex flex-col justify-between items-center max-w-2xl py-1 my-auto">
              <div className="w-full flex items-center justify-center my-auto"><CentralReactorHUD voiceState={activeMode} /></div>
              <div className="w-full flex flex-col items-center justify-center mt-auto mb-3"><VoiceWaveform voiceState={activeMode} onToggleMic={() => void toggleVoice()} /></div>
              <div className="w-full flex items-center justify-center"><CommandInput onSendCommand={(text) => void executeCommand(text)} disabled={busy || !backendOnline || activeMode === 'listening'} /></div>
            </div>
          ) : (
            <ModuleViews activeTab={activeTab} onBackToHome={() => setActiveTab('home')} onExecuteCommand={(text) => void executeCommand(text)} applications={applications} />
          )}
        </main>
        <RightSidebar systemStatus={systemStatus} applications={applications} activities={activities} onAppClick={(app) => void executeCommand(`open ${app.name}`)} />
      </div>
      <BottomStatusBar lastActionNotice={statusText} />
    </div>
  );
}
