import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ApiService } from '../../../core/services/api.service';
import { McpServerService } from '../../../core/services/mcp-server.service';
import { OfficialServerService } from '../../../core/services/official-server.service';

@Component({
  selector: 'app-backend-test',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './backend-test.html',
  styleUrl: './backend-test.scss'
})
export class BackendTestComponent implements OnInit {
  testResults: any = {};
  isLoading = false;
  currentTest = '';

  constructor(
    private apiService: ApiService,
    private mcpServerService: McpServerService,
    private officialServerService: OfficialServerService
  ) {}

  ngOnInit() {
    this.runAllTests();
  }

  runAllTests() {
    this.isLoading = true;
    this.testResults = {};

    // Test health endpoint
    this.testHealth();
    
    // Test servers endpoint
    this.testServers();
    
    // Test official servers
    this.testOfficialServers();
  }

  testHealth() {
    this.currentTest = 'Testing health endpoint...';
    this.apiService.healthCheck().subscribe({
      next: (data) => {
        this.testResults.health = { success: true, data };
        console.log('✅ Health check passed:', data);
      },
      error: (error) => {
        this.testResults.health = { success: false, error: error.message };
        console.error('❌ Health check failed:', error);
      }
    });
  }

  testServers() {
    this.currentTest = 'Testing servers endpoint...';
    this.mcpServerService.getServers().subscribe({
      next: (data) => {
        this.testResults.servers = { success: true, data, count: data.length };
        console.log('✅ Servers endpoint passed:', data);
      },
      error: (error) => {
        this.testResults.servers = { success: false, error: error.message };
        console.error('❌ Servers endpoint failed:', error);
      }
    });
  }

  testOfficialServers() {
    this.currentTest = 'Testing official servers endpoint...';
    this.officialServerService.getRegistry().subscribe({
      next: (data) => {
        this.testResults.officialServers = { 
          success: true, 
          data, 
          serverCount: data.servers?.length || 0,
          categoryCount: data.categories?.length || 0
        };
        console.log('✅ Official servers endpoint passed:', data);
        this.isLoading = false;
        this.currentTest = 'All tests completed!';
      },
      error: (error) => {
        this.testResults.officialServers = { success: false, error: error.message };
        console.error('❌ Official servers endpoint failed:', error);
        this.isLoading = false;
        this.currentTest = 'Tests completed with errors.';
      }
    });
  }

  retryTest(testName: string) {
    switch(testName) {
      case 'health':
        this.testHealth();
        break;
      case 'servers':
        this.testServers();
        break;
      case 'officialServers':
        this.testOfficialServers();
        break;
    }
  }
}
