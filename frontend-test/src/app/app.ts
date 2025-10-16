import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { BackendTestComponent } from './shared/components/backend-test/backend-test';
import { provideHttpClient } from '@angular/common/http';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, BackendTestComponent],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {
  protected readonly title = signal('MCPHub Frontend Test');
}
