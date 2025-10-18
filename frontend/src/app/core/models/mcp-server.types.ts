// MCP Server Types - Updated for FastAPI Backend
export interface McpServer {
  id: number;
  name: string;
  description?: string;
  server_type: 'file' | 'database' | 'kafka' | 'messaging' | 'knowledge' | 
               'filesystem' | 'monitoring' | 'api' | 'custom';
  configuration: Record<string, any>;
  status: 'active' | 'inactive' | 'error' | 'configuring';
  
  // NEW: Official server support
  is_official: boolean;
  repository_url?: string;
  installation_method?: 'npm' | 'remote' | 'docker';
  package_name?: string;
  package_version?: string;
  
  created_at: string;
  updated_at: string;
  created_by?: string;  // NEW: Track who created the server
}

// NEW: Interface for creating servers
export interface McpServerCreate {
  name: string;
  description?: string;
  server_type: string;
  configuration: Record<string, any>;
  endpoint_url?: string;
  port?: number;
  use_ssl?: boolean;
}

// NEW: Interface for server connections
export interface McpConnection {
  id: number;
  server_id: number;
  connection_id: string;
  client_ip?: string;
  user_agent?: string;
  protocol_version?: string;
  status: string;
  connected_at: string;
  last_activity: string;
  disconnected_at?: string;
}

// NEW: Updated for FastAPI backend
export interface OfficialServerRegistry {
  official_servers: Record<string, OfficialServer>;
  community_servers: Record<string, OfficialServer>;  // NEW: Community servers
  categories: Record<string, ServerCategory>;
}

export interface OfficialServer {
  name: string;
  type: string;
  description: string;
  category: string;
  status: 'official' | 'community';  // Updated: official or community
  installation: {
    method: 'npm' | 'remote' | 'docker' | 'manual';
    package?: string;  // Optional since not all servers have packages
    endpoint?: string; // NEW: For remote servers
  };
  capabilities: string[];
  configuration: {
    required_env: string[];   // Always defined (empty array if none)
    optional_env: string[];   // Always defined (empty array if none)  
    required_args: string[];  // Always defined (empty array if none)
  };
  repository?: string;  // NEW: GitHub repository link
}

export interface ServerCategory {
  display_name: string;
  description: string;
  icon: string;
}

export interface ServerPrerequisite {
  id: string;
  name: string;
  description: string;
  required: boolean;
  version?: string;
  installUrl?: string;
}

export interface ConfigurationOption {
  key: string;
  name: string;
  description: string;
  required: boolean;
  type: 'string' | 'number' | 'boolean';
  defaultValue?: any;
  options?: string[];
}

export interface InstallationStep {
  id: string;
  name: string;
  description: string;
  command?: string;
  type: 'command' | 'download' | 'extract' | 'configure';
  retryable: boolean;
}

// Updated for FastAPI backend
export interface InstallationGuide {
  server_name: string;
  display_name: string;
  installation_method: string;
  prerequisites: ServerPrerequisite[];    // Keep existing structure for compatibility
  installation_steps: InstallationStep[]; // Keep existing structure for compatibility
  configuration_steps?: string[];         // NEW: Optional configuration steps
  example_usage?: string[];               // NEW: Optional usage examples
  troubleshooting: string[];
  configurationOptions?: ConfigurationOption[]; // Keep for compatibility
}

export interface KafkaConfig {
  bootstrap_servers: string;
  security_protocol: 'PLAINTEXT' | 'SSL' | 'SASL_PLAINTEXT' | 'SASL_SSL';
  sasl_mechanism?: string;
  username?: string;
  password?: string;
}

export interface KafkaTopicConfig {
  name: string;
  partitions: number;
  replication_factor: number;
  config: Record<string, string>;
}

export interface KafkaTestResult {
  success: boolean;
  message: string;
  details?: any;
}