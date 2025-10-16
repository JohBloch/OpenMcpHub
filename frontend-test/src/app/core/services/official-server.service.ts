import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { ApiService } from './api.service';
import { OfficialServer, OfficialServerRegistry, ServerCategory } from '../models/mcp-server.types';

@Injectable({
  providedIn: 'root'
})
export class OfficialServerService {

  constructor(private apiService: ApiService) {}

  /**
   * Get complete official server registry
   */
  getRegistry(): Observable<OfficialServerRegistry> {
    return this.apiService.get<OfficialServerRegistry>('/official-servers/registry');
  }

  /**
   * Get all server categories
   */
  getCategories(): Observable<ServerCategory[]> {
    return this.apiService.get<ServerCategory[]>('/official-servers/categories');
  }

  /**
   * Get servers by category
   */
  getServersByCategory(category: string): Observable<OfficialServer[]> {
    return this.apiService.get<OfficialServer[]>(`/official-servers/category/${category}`);
  }

  /**
   * Search official servers
   */
  searchServers(query: string): Observable<OfficialServer[]> {
    return this.apiService.get<OfficialServer[]>(`/official-servers/search?q=${encodeURIComponent(query)}`);
  }

  /**
   * Get specific official server by name
   */
  getOfficialServer(name: string): Observable<OfficialServer> {
    return this.apiService.get<OfficialServer>(`/official-servers/${name}`);
  }

  /**
   * Install official server (create MCP server from official template)
   */
  installOfficialServer(name: string, customConfig?: any): Observable<any> {
    const payload = { server_name: name, ...customConfig };
    return this.apiService.post<any>('/official-servers/install', payload);
  }

  /**
   * Get featured servers
   */
  getFeaturedServers(): Observable<OfficialServer[]> {
    return this.apiService.get<OfficialServer[]>('/official-servers/featured');
  }

  /**
   * Get recently updated servers
   */
  getRecentlyUpdated(): Observable<OfficialServer[]> {
    return this.apiService.get<OfficialServer[]>('/official-servers/recent');
  }
}