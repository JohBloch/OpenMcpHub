import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { ApiService } from './api.service';
import { McpServer, McpServerCreate, McpConnection } from '../models/mcp-server.types';

@Injectable({
  providedIn: 'root'
})
export class McpServerService {
  
  constructor(private apiService: ApiService) {}

  /**
   * Get all MCP servers
   */
  getServers(): Observable<McpServer[]> {
    return this.apiService.get<McpServer[]>('/servers');
  }

  /**
   * Get specific MCP server by ID
   */
  getServer(id: number): Observable<McpServer> {
    return this.apiService.get<McpServer>(`/servers/${id}`);
  }

  /**
   * Create new MCP server
   */
  createServer(server: McpServerCreate): Observable<McpServer> {
    return this.apiService.post<McpServer>('/servers', server);
  }

  /**
   * Update existing MCP server
   */
  updateServer(id: number, server: Partial<McpServerCreate>): Observable<McpServer> {
    return this.apiService.put<McpServer>(`/servers/${id}`, server);
  }

  /**
   * Delete MCP server
   */
  deleteServer(id: number): Observable<any> {
    return this.apiService.delete<any>(`/servers/${id}`);
  }

  /**
   * Start MCP server
   */
  startServer(id: number): Observable<any> {
    return this.apiService.post<any>(`/servers/${id}/start`, {});
  }

  /**
   * Stop MCP server
   */
  stopServer(id: number): Observable<any> {
    return this.apiService.post<any>(`/servers/${id}/stop`, {});
  }

  /**
   * Restart MCP server
   */
  restartServer(id: number): Observable<any> {
    return this.apiService.post<any>(`/servers/${id}/restart`, {});
  }

  /**
   * Get server status
   */
  getServerStatus(id: number): Observable<any> {
    return this.apiService.get<any>(`/servers/${id}/status`);
  }

  /**
   * Get server connections
   */
  getServerConnections(id: number): Observable<McpConnection[]> {
    return this.apiService.get<McpConnection[]>(`/servers/${id}/connections`);
  }

  /**
   * Test server connection
   */
  testConnection(id: number): Observable<any> {
    return this.apiService.post<any>(`/servers/${id}/test`, {});
  }
}