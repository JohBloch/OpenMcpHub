import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { LoginComponent } from './features/auth/login.component';
import { McpServersSearchComponent } from './features/mcp-servers/mcp-servers-search.component';
import { BackendTestComponent } from './shared/components/backend-test/backend-test';

export const routes: Routes = [
	{ path: '', redirectTo: 'backend-test', pathMatch: 'full' },
	{ path: 'backend-test', component: BackendTestComponent },
	{ path: 'login', component: LoginComponent },
	{ path: 'mcp-servers', canActivate: [authGuard], component: McpServersSearchComponent },
];
