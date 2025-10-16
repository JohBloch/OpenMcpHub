# OpenMcpUI Implementation Prompt - Official MCP Server APIs & Kafka KRaft Testing

## Project Context
You are working on **OpenMcpUI**, a React-based frontend for MCPHub - a management platform for Model Context Protocol (MCP) servers. The backend has been modernized with **FastAPI + SQLModel** and now includes support for **official MCP servers** and **modern Kafka KRaft mode** (no Zookeeper).

## New Backend APIs to Integrate

### 1. Official MCP Server Management APIs

```typescript
// Base API URL
const API_BASE = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api/v1'

// Official Server Registry
GET    /api/v1/official-servers/registry           // Full registry of official servers
GET    /api/v1/official-servers/categories         // Server categories (messaging, database, etc.)
GET    /api/v1/official-servers/category/{name}    // Servers in specific category
GET    /api/v1/official-servers/server/{name}/config    // Server configuration details
GET    /api/v1/official-servers/server/{name}/status    // Server availability status
POST   /api/v1/official-servers/sync               // Sync official servers to database
POST   /api/v1/official-servers/server/{name}/install  // Install official server
GET    /api/v1/official-servers/recommendations    // Smart server recommendations
GET    /api/v1/official-servers/installation-guide/{name} // Installation guide
```

### 2. Enhanced MCP Server APIs (existing, but with new fields)

```typescript
// Updated MCP Server model includes:
interface McpServer {
  id: number
  name: string
  description?: string
  server_type: 'file' | 'database' | 'kafka' | 'messaging' | 'knowledge' | 'filesystem' | 'monitoring' | 'api' | 'custom'
  configuration: Record<string, any>
  status: 'active' | 'inactive' | 'error' | 'configuring'
  
  // NEW FIELDS for official servers
  is_official: boolean
  repository_url?: string
  installation_method?: string  // 'npm', 'remote', 'docker'
  package_name?: string
  package_version?: string
  
  created_at: string
  updated_at: string
}
```

## Implementation Requirements

### 1. Official Server Discovery Page
Create a new page/component: `OfficialServersPage.tsx`

**Features needed:**
- **Server Categories**: Display servers organized by categories (messaging, database, knowledge, etc.)
- **Server Cards**: Show server name, description, status, installation method
- **One-Click Install**: Button to install official servers with progress indication
- **Status Indicators**: Show if server is available, installed, or has issues
- **Search & Filter**: Filter by category, server type, installation method

### 2. Server Installation Wizard
Create component: `ServerInstallationWizard.tsx`

**Features needed:**
- **Prerequisites Check**: Display installation requirements
- **Configuration Form**: Dynamic form based on server requirements
- **Step-by-step Guide**: Show installation progress
- **Error Handling**: Display helpful error messages and troubleshooting

### 3. Kafka KRaft Testing Interface
Create component: `KafkaTestInterface.tsx`

**Features needed:**
- **Connection Testing**: Test connection to Kafka KRaft cluster
- **Topic Management**: Create, list, delete Kafka topics
- **Message Producer**: Send test messages to topics
- **Message Consumer**: Read messages from topics
- **Health Monitoring**: Show Kafka cluster health and metrics

### 4. Enhanced Server Management
Update existing `ServerManagement.tsx`

**Features needed:**
- **Official vs Custom**: Visual distinction between official and custom servers
- **Installation Status**: Show installation method and package info for official servers
- **Update Management**: Check for updates to official servers
- **Repository Links**: Link to official repositories

## Sample API Responses

### Official Server Registry Response
```json
{
  "official_servers": {
    "confluent-kafka": {
      "name": "Confluent Kafka MCP Server",
      "type": "messaging",
      "description": "Official Confluent server for Kafka and Confluent Cloud REST APIs",
      "category": "messaging",
      "status": "official",
      "installation": {
        "method": "npm",
        "package": "@confluentinc/mcp-confluent"
      },
      "capabilities": ["kafka_cluster_management", "topic_management", "confluent_cloud_api"],
      "configuration": {
        "required_env": ["CONFLUENT_CLOUD_API_KEY", "CONFLUENT_CLOUD_API_SECRET", "KAFKA_BOOTSTRAP_SERVERS"],
        "optional_env": ["KAFKA_SECURITY_PROTOCOL", "KAFKA_SASL_MECHANISM"]
      }
    }
  },
  "categories": {
    "messaging": {
      "display_name": "Messaging & Streaming",
      "description": "Kafka, RabbitMQ, and other message brokers",
      "icon": "message-square"
    }
  }
}
```

### Installation Guide Response
```json
{
  "server_name": "confluent-kafka",
  "display_name": "Confluent Kafka MCP Server",
  "installation_method": "npm",
  "prerequisites": [
    "Node.js 18+ and npm installed",
    "Kafka cluster accessible",
    "Confluent Cloud API credentials (if using Confluent Cloud)"
  ],
  "installation_steps": [
    "Install the package: npm install @confluentinc/mcp-confluent",
    "Add to your MCP client configuration"
  ],
  "configuration_steps": [
    "Set required environment variables:",
    "  - CONFLUENT_CLOUD_API_KEY",
    "  - CONFLUENT_CLOUD_API_SECRET",
    "  - KAFKA_BOOTSTRAP_SERVERS"
  ],
  "troubleshooting": [
    "Verify Kafka bootstrap servers are accessible",
    "Check API credentials and permissions"
  ]
}
```

## Kafka KRaft Testing Scenarios

### 1. Connection Test
```typescript
// Test connection to Kafka KRaft cluster (no Zookeeper)
const testKafkaConnection = async () => {
  const config = {
    bootstrap_servers: "localhost:9092",
    security_protocol: "PLAINTEXT"
  }
  
  // Should connect without Zookeeper dependency
  const response = await fetch(`${API_BASE}/kafka/test-connection`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config)
  })
}
```

### 2. Topic Operations
```typescript
// Create test topic
const createTestTopic = async () => {
  const topicConfig = {
    name: "mcp-test-topic",
    partitions: 3,
    replication_factor: 1,
    config: {
      "cleanup.policy": "delete",
      "retention.ms": "86400000"
    }
  }
  
  const response = await fetch(`${API_BASE}/kafka/topics`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(topicConfig)
  })
}
```

## UI/UX Requirements

### 1. Visual Design
- **Official Badge**: Clear visual indicator for official servers
- **Status Icons**: Green (available), yellow (configuring), red (error)
- **Category Icons**: Use meaningful icons for each category
- **Installation Progress**: Progress bars for installation steps

### 2. User Experience
- **Smart Recommendations**: Suggest relevant servers based on user's setup
- **Quick Start**: One-click installation for popular servers
- **Error Recovery**: Clear error messages with suggested fixes
- **Documentation Links**: Easy access to official documentation

### 3. Testing Interface
- **Real-time Updates**: Live status updates during testing
- **Log Viewer**: Show connection logs and error details
- **Interactive Forms**: Dynamic configuration based on server type

## Expected Components to Create/Update

1. **`src/pages/OfficialServersPage.tsx`** - Main official servers discovery
2. **`src/components/ServerInstallationWizard.tsx`** - Installation wizard
3. **`src/components/KafkaTestInterface.tsx`** - Kafka testing interface
4. **`src/components/OfficialServerCard.tsx`** - Server display component
5. **`src/services/officialServersApi.ts`** - API service layer
6. **`src/hooks/useOfficialServers.ts`** - React hooks for server management
7. **`src/types/officialServers.ts`** - TypeScript types

## Testing Strategy

### 1. Official Server Integration
- Test discovery of official servers
- Test one-click installation flow
- Verify configuration validation
- Test error handling and recovery

### 2. Kafka KRaft Validation
- Verify connection without Zookeeper
- Test topic CRUD operations
- Validate message production/consumption
- Monitor cluster health

### 3. Backwards Compatibility
- Ensure existing custom servers still work
- Verify migration from old server types
- Test mixed official/custom server environments

## Success Criteria

✅ **Official Server Discovery**: Users can browse and discover official MCP servers by category
✅ **One-Click Installation**: Users can install official servers with minimal configuration
✅ **Kafka KRaft Support**: Full support for modern Kafka without Zookeeper dependency
✅ **Configuration Validation**: Smart validation and helpful error messages
✅ **Testing Interface**: Interactive testing of Kafka connections and operations
✅ **Documentation Integration**: Easy access to installation guides and troubleshooting

This implementation will modernize MCPHub with official server support and ensure compatibility with the latest Kafka KRaft architecture. Focus on user experience and make the transition from custom to official servers seamless.