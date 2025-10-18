import { Routes } from '@angular/router';
import { LayoutComponent } from './layout/layout.component';
import { authGuard, groupGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  {
    path: '',
    component: LayoutComponent,
    children: [
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
      {
        path: 'dashboard',
        loadComponent: () => import('./features/dashboard/dashboard.component').then(m => m.DashboardComponent),
        canActivate: [authGuard]
      },
      {
        path: 'admin',
        canActivate: [authGuard, groupGuard('Administrators')],
        children: [
          {
            path: 'servers',
            loadComponent: () => import('./features/admin/admin-servers.component').then(m => m.AdminServersComponent)
          },
          {
            path: 'create',
            loadComponent: () => import('./features/admin').then(m => m.AdminCreateServerComponent)
          },
          {
            path: 'install',
            loadComponent: () => import('./features/server-management/server-installation-page.component').then(m => m.ServerInstallationPageComponent)
          },
          { path: '', redirectTo: 'servers', pathMatch: 'full' }
        ]
      },
      {
        path: 'client',
        canActivate: [authGuard],
        children: [
          {
            path: 'select',
            loadComponent: () => import('./features/client/client-select.component').then(m => m.ClientSelectComponent)
          },
          {
            path: 'console',
            loadComponent: () => import('./features/client/client-console.component').then(m => m.ClientConsoleComponent)
          },
          { path: '', redirectTo: 'select', pathMatch: 'full' }
        ]
      },
      {
        path: 'mcp-servers',
        canActivate: [authGuard],
        children: [
          {
            path: 'official',
            loadComponent: () => import('./features/mcp-servers/official-servers.component').then(m => m.OfficialServersPage)
          },
          {
            path: 'kafka-testing',
            loadComponent: () => import('./features/kafka-testing/kafka-test-interface.component').then(m => m.KafkaTestInterfaceComponent),
            canActivate: [authGuard]
          },
          { path: '', redirectTo: 'official', pathMatch: 'full' }
        ]
      },
    ]
  },
  {
    path: 'auth',
    children: [
      {
        path: 'login',
        loadComponent: () => import('./features/auth/login.component').then(m => m.LoginComponent)
      }
    ]
  },
  {
    path: 'unauthorized',
    loadComponent: () => import('./shared/components/unauthorized.component').then(m => m.UnauthorizedComponent)
  },
  {
    path: '**',
    redirectTo: '/dashboard'
  }
];
