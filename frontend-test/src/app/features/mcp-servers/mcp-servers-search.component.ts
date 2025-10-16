import { Component, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { OfficialServerService } from '../../core/services/official-server.service';

interface SearchResultItem {
  name: string;
  title: string;
  description?: string;
  categories?: string[];
  type?: string;
  status?: string;
  capabilities?: string[];
  repository?: string;
  install?: {
    npm?: string;
    docker?: string;
    source?: string;
    endpoint?: string;
    method?: string;
  };
}

@Component({
  selector: 'app-mcp-servers-search',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
  <section class="mcp-search">
    <h2>MCP Servers</h2>
    <div class="controls">
      <input
        type="text"
        [(ngModel)]="query"
        (keyup.enter)="runSearch()"
        placeholder="Søg efter MCP servers (navn, beskrivelse, capability...)" />
      <button (click)="runSearch()">Søg</button>
    </div>

    <div class="meta" *ngIf="searched()">
      <span>Resultater: {{ results().length }}</span>
    </div>

    <ul class="result-list">
      <li *ngFor="let s of results()" class="result-item">
        <div class="header">
          <strong>{{ s.title || s.name }}</strong>
          <span class="badge" [class.official]="s.status==='official'">{{ s.status || 'community' }}</span>
          <span class="type">{{ s.type }}</span>
        </div>
        <div class="desc">{{ s.description }}</div>
        <div class="origin">
          <span class="label">Kilde:</span>
          <span>{{ (s.status || 'community') | titlecase }}</span>
          <span *ngIf="repoHost(s)">· {{ repoHost(s) }}</span>
          <span *ngIf="s.install?.method">· {{ s.install?.method }}</span>
        </div>
        <div class="cats" *ngIf="s.categories?.length">
          <span class="label">Kategori:</span>
          <span>{{ s.categories.join(', ') }}</span>
        </div>
        <div class="caps" *ngIf="s.capabilities?.length">
          <span class="cap" *ngFor="let c of s.capabilities">{{ c }}</span>
        </div>
        <div class="links">
          <a *ngIf="s.repository" [href]="s.repository" target="_blank" rel="noopener">Repo</a>
          <span *ngIf="s.install?.npm">npm: {{ s.install?.npm }}</span>
          <span *ngIf="s.install?.docker">docker: {{ s.install?.docker }}</span>
          <span *ngIf="s.install?.endpoint">endpoint: {{ s.install?.endpoint }}</span>
        </div>
      </li>
    </ul>
  </section>
  `,
  styles: [`
    .mcp-search { padding: 1rem; max-width: 960px; margin: 0 auto; }
    .controls { display: flex; gap: .5rem; margin-bottom: 1rem; }
    input[type=text] { flex: 1; padding: .5rem .75rem; }
    button { padding: .5rem .75rem; }
    .meta { color: #666; margin-bottom: .5rem; }
    .result-list { list-style: none; padding: 0; display: grid; gap: .75rem; }
    .result-item { border: 1px solid #eee; border-radius: 8px; padding: .75rem; }
    .header { display: flex; align-items: center; gap: .5rem; }
    .badge { background: #f2f2f2; border-radius: 999px; padding: .1rem .5rem; font-size: .8rem; }
    .badge.official { background: #e8f5e9; color: #1b5e20; }
    .type { color: #555; font-size: .85rem; }
  .desc { margin: .35rem 0 .5rem; color: #333; }
  .origin, .cats { color: #444; margin: .15rem 0; font-size: .9rem; }
  .label { color: #666; margin-right: .25rem; }
    .caps { display: flex; flex-wrap: wrap; gap: .35rem; }
    .cap { background: #f6f7f9; border: 1px solid #e1e4e8; border-radius: 4px; padding: .1rem .4rem; font-size: .8rem; }
    .links { display: flex; gap: .75rem; margin-top: .5rem; color: #333; }
    .links a { text-decoration: none; color: #0b5fd7; }
  `]
})
export class McpServersSearchComponent {
  query = '';
  private _searched = signal(false);
  results = signal<SearchResultItem[]>([]);

  searched = computed(() => this._searched());

  constructor(private official: OfficialServerService) {}

  runSearch(): void {
    const q = (this.query || '').trim();
    this._searched.set(true);
    this.official.searchServers(q || '').subscribe({
      next: (res: any) => {
        // API returns an array of normalized items (see backend route /official-servers/search)
        this.results.set(res as SearchResultItem[]);
      },
      error: (err) => {
        console.error('Search failed', err);
        this.results.set([]);
      }
    });
  }

  // Show repo host like github.com for quick origin insight
  repoHost(s: SearchResultItem): string | null {
    try {
      if (!s.repository) return null;
      const u = new URL(s.repository);
      return u.hostname;
    } catch {
      return null;
    }
  }

  // Auto-run search on first render to show all
  ngOnInit(): void {
    this.runSearch();
  }
}
