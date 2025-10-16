// Core interfaces for MCPHub backend integration

export interface McpServer {
  id?: number;
  name: string;
  description?: string;
  command: string;
  args?: string[];
  env?: Record<string, string>;
  is_active?: boolean;
  port?: number;
  created_at?: string;
  updated_at?: string;
}

export interface McpServerCreate {
  name: string;
  description?: string;
  command: string;
  args?: string[];
  env?: Record<string, string>;
  port?: number;
}

export interface McpConnection {
  id?: number;
  server_id: number;
  status: 'connected' | 'disconnected' | 'error';
  endpoint?: string;
  last_ping?: string;
  error_message?: string;
  created_at?: string;
}

export interface OfficialServer {
  name: string;
  title: string;
  description: string;
  author: string;
  homepage?: string;
  license?: string;
  keywords?: string[];
  categories: string[];
  install: {
    npm?: string;
    pip?: string;
    docker?: string;
    source?: string;
  };
  configuration: {
    command: string;
    args?: string[];
    env?: Record<string, string>;
  };
  requirements?: {
    os?: string[];
    node?: string;
    python?: string;
  };
}

export interface ServerCategory {
  id: string;
  name: string;
  description: string;
  count?: number;
}

export interface OfficialServerRegistry {
  categories: ServerCategory[];
  servers: OfficialServer[];
  last_updated: string;
  version: string;
}

export interface ApiResponse<T> {
  data?: T;
  message?: string;
  error?: string;
  details?: any;
}

export interface HealthResponse {
  status: string;
  timestamp: string;
  version?: string;
  database?: string;
}