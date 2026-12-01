import { JarvisCommandResult } from '../types';

export function processJarvisCommand(rawCommand: string): JarvisCommandResult {
  const cmd = rawCommand.trim().toLowerCase();

  // App Launches / Closes
  if (cmd.includes('chrome') || cmd.includes('browser') || cmd.includes('google')) {
    if (cmd.includes('close') || cmd.includes('kill') || cmd.includes('exit')) {
      return {
        action: 'Close Google Chrome',
        spokenResponse: 'Terminating Google Chrome background process, Sir.',
        category: 'app',
        targetApp: 'chrome',
        systemUpdate: { cpu: 8, memory: 38 },
        newActivity: 'Closed Google Chrome',
      };
    }
    return {
      action: 'Launch Google Chrome',
      spokenResponse: 'Opening Google Chrome now, Sir. Restoring your previous session tabs.',
      category: 'app',
      targetApp: 'chrome',
      systemUpdate: { cpu: 19, memory: 52, network: 24.8 },
      newActivity: 'Opened Chrome (Active Window)',
    };
  }

  if (cmd.includes('spotify') || cmd.includes('music') || cmd.includes('song')) {
    if (cmd.includes('close') || cmd.includes('pause') || cmd.includes('stop')) {
      return {
        action: 'Spotify Control',
        spokenResponse: 'Pausing audio playback and minimizing Spotify to system tray, Sir.',
        category: 'app',
        targetApp: 'spotify',
        systemUpdate: { cpu: 11, memory: 44 },
        newActivity: 'Paused Spotify playback',
      };
    }
    return {
      action: 'Launch Spotify',
      spokenResponse: 'Bringing Spotify to the foreground, Sir. AC/DC playlist is queued and ready.',
      category: 'app',
      targetApp: 'spotify',
      systemUpdate: { cpu: 15, memory: 49, network: 16.2 },
      newActivity: 'Opened Spotify',
    };
  }

  if (cmd.includes('vscode') || cmd.includes('vs code') || cmd.includes('visual studio') || cmd.includes('code')) {
    return {
      action: 'Launch Visual Studio Code',
      spokenResponse: 'Opening Visual Studio Code workspace, Sir. Compiler environment is synchronized.',
      category: 'app',
      targetApp: 'vscode',
      systemUpdate: { cpu: 28, memory: 56 },
      newActivity: 'Switched to Visual Studio Code',
    };
  }

  if (cmd.includes('explorer') || cmd.includes('folder') || cmd.includes('directory') || cmd.includes('finder')) {
    return {
      action: 'Launch Windows Explorer',
      spokenResponse: 'Opening Windows Explorer directory for your active project files.',
      category: 'app',
      targetApp: 'explorer',
      systemUpdate: { cpu: 14, memory: 46 },
      newActivity: 'Opened Windows Explorer',
    };
  }

  // Vision & Screen Analysis
  if (cmd.includes('analyze') || cmd.includes('scan') || cmd.includes('screen') || cmd.includes('vision')) {
    return {
      action: 'Optical Screen Analysis',
      spokenResponse: 'Analyzing active display buffer, Sir. Optical character recognition complete; all telemetry parameters are nominal.',
      category: 'vision',
      systemUpdate: { cpu: 32, memory: 51, network: 18.5 },
      newActivity: 'Screen analyzed (HUD scan complete)',
    };
  }

  // File Operations
  if (cmd.includes('resume') || cmd.includes('pdf') || cmd.includes('find file') || cmd.includes('search file')) {
    return {
      action: 'File Search',
      spokenResponse: 'Found resume.pdf in C:/Users/Tony/Documents. Verified checksum intact.',
      category: 'files',
      systemUpdate: { cpu: 16, memory: 47, disk: 37 },
      newActivity: 'Found file: resume.pdf',
    };
  }

  // Diagnostics & Status
  if (cmd.includes('status') || cmd.includes('diagnostic') || cmd.includes('cpu') || cmd.includes('memory') || cmd.includes('health')) {
    return {
      action: 'Full System Diagnostic',
      spokenResponse: 'Core systems operational, Sir. CPU load is at 12%, memory allocation 48%, network throughput steady at 12.4 megabits per second.',
      category: 'system',
      systemUpdate: { cpu: 12, memory: 48, disk: 36, network: 12.4 },
      newActivity: 'Full system diagnostic executed',
    };
  }

  // Protocols & Iron Man lore
  if (cmd.includes('protocol') || cmd.includes('house party') || cmd.includes('clean slate') || cmd.includes('mark')) {
    return {
      action: 'Mark Protocol Authorization',
      spokenResponse: 'Autonomous defense protocols are standing by, Sir. Arc reactor output stabilized at optimal capacity.',
      category: 'general',
      systemUpdate: { cpu: 45, memory: 59, network: 38.0 },
      newActivity: 'Autonomous armor telemetry synchronized',
    };
  }

  if (cmd.includes('who are you') || cmd.includes('what are you') || cmd.includes('jarvis')) {
    return {
      action: 'Identification',
      spokenResponse: 'I am J.A.R.V.I.S — Just A Rather Very Intelligent System. At your service, Sir.',
      category: 'chat',
      newActivity: 'Handled identity query',
    };
  }

  if (cmd.includes('clear') || cmd.includes('reset')) {
    return {
      action: 'Reset Telemetry',
      spokenResponse: 'Resetting active telemetry buffers, Sir.',
      category: 'system',
      newActivity: 'Telemetry reset',
    };
  }

  // Default response for arbitrary prompts
  return {
    action: `Command: "${rawCommand.slice(0, 30)}"`,
    spokenResponse: `Executing your directive, Sir. Analyzing "${rawCommand.slice(0, 40)}". All parameters updated.`,
    category: 'general',
    systemUpdate: { cpu: 22, memory: 49 },
    newActivity: `Executed: ${rawCommand.slice(0, 24)}...`,
  };
}
