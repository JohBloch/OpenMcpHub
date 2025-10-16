import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { HttpClient } from '@angular/common/http';
import { 
  OfficialServerRegistry, 
  OfficialServer, 
  ServerCategory, 
  InstallationGuide 
} from '../models/mcp-server.types';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class OfficialServerService {
  private readonly apiUrl = environment.apiUrl || 'http://localhost:8000/api/v1';

  constructor(private http: HttpClient) {}

  // Registry operations
  getRegistry(): Observable<OfficialServerRegistry> {
    return this.http.get<OfficialServerRegistry>(`${this.apiUrl}/official-servers/registry`);
  }

  getCategories(): Observable<Record<string, ServerCategory>> {
    return this.http.get<Record<string, ServerCategory>>(`${this.apiUrl}/official-servers/categories`);
  }

  getServersByCategory(category: string): Observable<Record<string, OfficialServer>> {
    return this.http.get<Record<string, OfficialServer>>(`${this.apiUrl}/official-servers/category/${category}`);
  }

  // Server details
  getServerConfig(serverName: string): Observable<OfficialServer> {
    return this.http.get<OfficialServer>(`${this.apiUrl}/official-servers/server/${serverName}/config`);
  }

  getServerStatus(serverName: string): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/official-servers/server/${serverName}/status`);
  }

  // Installation
  syncOfficialServers(): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/official-servers/sync`, {});
  }

  installServer(serverName: string, config?: any): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/official-servers/server/${serverName}/install`, config || {});
  }

  // Recommendations and guides
  getRecommendations(filters?: any): Observable<any[]> {
    const query = filters ? `?${new URLSearchParams(filters)}` : '';
    return this.http.get<any[]>(`${this.apiUrl}/official-servers/recommendations${query}`);
  }

  getInstallationGuide(serverName: string): Observable<InstallationGuide> {
    return this.http.get<InstallationGuide>(`${this.apiUrl}/official-servers/installation-guide/${serverName}`);
  }
}