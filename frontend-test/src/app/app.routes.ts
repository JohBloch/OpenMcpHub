import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { LoginComponent } from './features/auth/login.component';
import { McpServersSearchComponent } from './features/mcp-servers/mcp-servers-search.component';

export const routes: Routes = [
	{ path: '', redirectTo: 'mcp-servers', pathMatch: 'full' },
	{ path: 'login', component: LoginComponent },
	{ path: 'mcp-servers', canActivate: [authGuard], component: McpServersSearchComponent },
];
