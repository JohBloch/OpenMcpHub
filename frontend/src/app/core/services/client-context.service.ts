import { Injectable, signal } from '@angular/core';
import { McpServer } from '../models/mcp-server.types';

const STORAGE_KEY = 'selected_mcp_server';

@Injectable({ providedIn: 'root' })
export class ClientContextService {
  readonly selectedServer = signal<McpServer | null>(null);

  constructor() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        this.selectedServer.set(JSON.parse(raw));
      }
    } catch {}
  }

  setSelected(server: McpServer | null) {
    this.selectedServer.set(server);
    try {
      if (server) localStorage.setItem(STORAGE_KEY, JSON.stringify(server));
      else localStorage.removeItem(STORAGE_KEY);
    } catch {}
  }
}
