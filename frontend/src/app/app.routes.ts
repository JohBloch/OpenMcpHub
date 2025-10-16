import { Routes } from '@angular/router';
import { authGuard, groupGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  {
    path: '',
    redirectTo: '/dashboard',
    pathMatch: 'full'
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
    path: 'dashboard',
    loadComponent: () => import('./features/dashboard/dashboard.component').then(m => m.DashboardComponent),
    canActivate: [authGuard]
  },
  {
    path: 'admin',
    loadComponent: () => import('./features/dashboard/dashboard.component').then(m => m.DashboardComponent),
    canActivate: [authGuard, groupGuard('Administrators')]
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
        loadComponent: () => import('./features/kafka-testing/kafka-test-interface.component').then(m => m.KafkaTestInterfaceComponent)
      },
      {
        path: '',
        redirectTo: 'official',
        pathMatch: 'full'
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
