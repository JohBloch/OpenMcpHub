import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { 
  McpServer, 
  McpServerCreate,
  McpConnection,
  OfficialServerRegistry, 
  InstallationGuide, 
  KafkaConfig, 
  KafkaTopicConfig, 
  KafkaTestResult 
} from '../models/mcp-server.types';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class McpServerService {
  private readonly apiUrl = environment.apiUrl || 'http://localhost:8000/api/v1';

  constructor(private http: HttpClient) {}

  // Official Server Registry APIs
  getOfficialServersRegistry(): Observable<OfficialServerRegistry> {
    return this.http.get<OfficialServerRegistry>(`${this.apiUrl}/official-servers/registry`);
  }

  getServerCategories(): Observable<Record<string, any>> {
    return this.http.get<Record<string, any>>(`${this.apiUrl}/official-servers/categories`);
  }

  getServersByCategory(categoryName: string): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/official-servers/category/${categoryName}`);
  }

  getServerConfig(serverName: string): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/official-servers/server/${serverName}/config`);
  }

  getServerStatus(serverName: string): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/official-servers/server/${serverName}/status`);
  }

  syncOfficialServers(): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/official-servers/sync`, {});
  }

  installOfficialServer(serverName: string, config?: any): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/official-servers/server/${serverName}/install`, config || {});
  }

  // Test DB connection for official servers (postgres, mssql, oracle)
  testOfficialServerConnection(serverName: string, payload?: any): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/official-servers/server/${serverName}/test-connection`, payload || {});
  }

  getServerRecommendations(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/official-servers/recommendations`);
  }

  getInstallationGuide(serverName: string): Observable<InstallationGuide> {
    return this.http.get<InstallationGuide>(`${this.apiUrl}/official-servers/installation-guide/${serverName}`);
  }

  getServerInstallationGuide(serverId: string): Observable<InstallationGuide> {
    return this.http.get<InstallationGuide>(`${this.apiUrl}/servers/${serverId}/installation-guide`);
  }

  addInstalledServer(server: McpServer): Observable<McpServer> {
    return this.http.post<McpServer>(`${this.apiUrl}/servers/installed`, server);
  }

  // MCP Server CRUD APIs (Updated for FastAPI backend)
  getServers(): Observable<McpServer[]> {
    return this.http.get<McpServer[]>(`${this.apiUrl}/servers`);
  }

  getServer(id: number): Observable<McpServer> {
    return this.http.get<McpServer>(`${this.apiUrl}/servers/${id}`);
  }

  createServer(server: any): Observable<McpServer> {
    return this.http.post<McpServer>(`${this.apiUrl}/servers`, server);
  }

  updateServer(id: number, server: Partial<McpServer>): Observable<McpServer> {
    return this.http.put<McpServer>(`${this.apiUrl}/servers/${id}`, server);
  }

  deleteServer(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/servers/${id}`);
  }

  // NEW: Server management operations
  startServer(id: number): Observable<void> {
    return this.http.post<void>(`${this.apiUrl}/servers/${id}/start`, {});
  }

  stopServer(id: number): Observable<void> {
    return this.http.post<void>(`${this.apiUrl}/servers/${id}/stop`, {});
  }

  restartServer(id: number): Observable<void> {
    return this.http.post<void>(`${this.apiUrl}/servers/${id}/restart`, {});
  }

  // NEW: Health check
  checkServerHealth(id: number): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/servers/${id}/health`);
  }

  // NEW: Connections
  getServerConnections(id: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/servers/${id}/connections`);
  }

  // Kafka KRaft Testing APIs
  testKafkaConnection(config: KafkaConfig): Observable<KafkaTestResult> {
    return this.http.post<KafkaTestResult>(`${this.apiUrl}/kafka/test-connection`, config);
  }

  getKafkaTopics(config: KafkaConfig): Observable<string[]> {
    return this.http.post<string[]>(`${this.apiUrl}/kafka/topics/list`, config);
  }

  createKafkaTopic(config: KafkaConfig, topicConfig: KafkaTopicConfig): Observable<KafkaTestResult> {
    return this.http.post<KafkaTestResult>(`${this.apiUrl}/kafka/topics`, {
      kafka_config: config,
      topic_config: topicConfig
    });
  }

  deleteKafkaTopic(config: KafkaConfig, topicName: string): Observable<KafkaTestResult> {
    return this.http.delete<KafkaTestResult>(`${this.apiUrl}/kafka/topics/${topicName}`, {
      body: config
    });
  }

  sendKafkaMessage(config: KafkaConfig, topic: string, message: any): Observable<KafkaTestResult> {
    return this.http.post<KafkaTestResult>(`${this.apiUrl}/kafka/produce`, {
      kafka_config: config,
      topic,
      message
    });
  }

  consumeKafkaMessages(config: KafkaConfig, topic: string, maxMessages: number = 10): Observable<any[]> {
    return this.http.post<any[]>(`${this.apiUrl}/kafka/consume`, {
      kafka_config: config,
      topic,
      max_messages: maxMessages
    });
  }

  getKafkaClusterHealth(config: KafkaConfig): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/kafka/health`, config);
  }

  // Interactive invoke for Console
  invoke(serverId: number, payload: { action: string; args?: any }): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/mcp/${serverId}/invoke`, payload);
  }

  // Q&A: Ask natural language questions (optionally scoped to a server name)
  ask(question: string, serverName?: string, limit: number = 5): Observable<any> {
    const body: any = { question, limit };
    if (serverName) body.server_name = serverName;
    return this.http.post<any>(`${this.apiUrl}/ask`, body);
  }

  // Schema Catalog (admin-protected endpoints)
  refreshSchemaCatalog(serverName?: string): Observable<any> {
    const body: any = serverName ? { server_name: serverName } : {};
    return this.http.post<any>(`${this.apiUrl}/schema/catalog/refresh`, body);
  }

  getSchemaCatalog(serverName?: string): Observable<any> {
    const url = serverName
      ? `${this.apiUrl}/schema/catalog?server_name=${encodeURIComponent(serverName)}`
      : `${this.apiUrl}/schema/catalog`;
    return this.http.get<any>(url);
  }
}