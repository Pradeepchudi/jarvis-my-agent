export type NavItem = 
  | 'home'
  | 'chat'
  | 'vision'
  | 'files'
  | 'browser'
  | 'applications'
  | 'tasks'
  | 'settings';

export interface SystemStatusData {
  cpu: number;
  memory: number;
  disk: number;
  network: number; // in Mbps
  networkHistory: number[];
}

export interface ActiveApplication {
  id: string;
  name: string;
  type: 'vscode' | 'chrome' | 'explorer' | 'spotify' | 'terminal' | 'other';
  status: 'Running' | 'Active' | 'Background';
  cpuUsage: string;
  memoryUsage: string;
  windowTitle?: string;
}

export interface ActivityItem {
  id: string;
  time: string;
  text: string;
  type: 'screen' | 'file' | 'app' | 'command' | 'system';
}

export type JarvisVoiceState = 'idle' | 'listening' | 'processing' | 'speaking';

export interface JarvisCommandResult {
  action: string;
  spokenResponse: string;
  category: 'app' | 'system' | 'vision' | 'files' | 'chat' | 'general';
  targetApp?: string;
  systemUpdate?: Partial<SystemStatusData>;
  newActivity?: string;
}
