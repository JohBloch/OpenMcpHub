# OpenMcpUI - Angular Application

A modern Angular application with comprehensive authentication support including Azure AD, OAuth, and basic authentication using Angular Material design system.

## 🚀 Features

- **Modern Angular 20+** with standalone components and zoneless architecture
- **Angular Material** - Comprehensive UI component library
- **Multiple Authentication Methods:**
  - Azure Active Directory (Azure AD) integration with MSAL
  - OAuth 2.0 support
  - Basic authentication with custom login
- **Group-based Authorization** - Support for AD groups
- **TypeScript** with strict mode
- **SCSS** for styling
- **Server-Side Rendering (SSR)** enabled
- **Reactive Forms** with validation
- **Guards and Interceptors** for security

## 📁 Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── core/                  # Core functionality (singletons)
│   │   │   ├── auth/              # Authentication services
│   │   │   ├── guards/            # Route guards
│   │   │   ├── services/          # Core services
│   │   │   └── interceptors/      # HTTP interceptors
│   │   ├── shared/                # Shared components, directives, pipes
│   │   │   ├── components/        # Reusable components
│   │   │   ├── directives/        # Custom directives
│   │   │   └── pipes/             # Custom pipes
│   │   ├── features/              # Feature modules
│   │   │   ├── auth/              # Authentication feature
│   │   │   └── dashboard/         # Dashboard feature
│   │   ├── layout/                # Layout components
│   │   ├── app.config.ts          # Application configuration
│   │   └── app.routes.ts          # Route configuration
│   └── environments/              # Environment configurations
└── package.json
```

## 🛠️ Setup Instructions

### Prerequisites

- Node.js 18+ 
- npm or yarn
- Angular CLI 20+

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Configure Azure AD (Optional)

If you want to use Azure AD authentication:

1. Register an application in Azure AD:
   - Go to Azure Portal → Azure Active Directory → App registrations
   - Click "New registration"
   - Set redirect URI to `http://localhost:4200` (development)

2. Update environment files:
   - Edit `src/environments/environment.ts`
   - Replace placeholders with your Azure AD configuration:
     ```typescript
     msalConfig: {
       auth: {
         clientId: 'your-azure-ad-client-id',
         authority: 'https://login.microsoftonline.com/your-tenant-id',
         redirectUri: 'http://localhost:4200',
       },
       // ...
     }
     ```

### 3. Configure API Backend (Optional)

Update the API URL in environment files:
```typescript
apiUrl: 'http://localhost:3000/api', // Your backend API URL
```

### 4. Run the Development Server

```bash
npm start
# or
ng serve
```

Navigate to `http://localhost:4200/`

## 🔐 Authentication Setup

### Azure AD Configuration

1. **App Registration**: Create an app registration in Azure AD
2. **API Permissions**: Add required Microsoft Graph permissions:
   - `User.Read` - Read user profile
   - `GroupMember.Read.All` - Read group memberships (optional)
3. **Authentication**: Configure redirect URIs for your environments

### Basic Authentication

The basic authentication is configured to work with a custom backend. Implement your backend API to handle:
- `POST /api/auth/login` - Login endpoint
- Return user object with groups array

### Group-Based Authorization

Users are assigned to groups which can be used for route protection:

```typescript
// Protect route with group requirement
{
  path: 'admin',
  component: AdminComponent,
  canActivate: [authGuard, groupGuard('Administrators')]
}
```

## 🎨 UI Framework Choice

**Angular Material** was chosen over Bootstrap because:
- **Better TypeScript Integration**: Native Angular components with full type safety
- **Consistent Design**: Material Design system provides cohesive UI/UX
- **Accessibility**: Built-in accessibility features (ARIA, keyboard navigation)
- **Tree Shaking**: Only import needed components, smaller bundle size
- **Angular Ecosystem**: Seamless integration with Angular features
- **Theming**: Advanced theming system with CSS custom properties

## Development server

To start a local development server, run:

```bash
ng serve
```

Once the server is running, open your browser and navigate to `http://localhost:4200/`. The application will automatically reload whenever you modify any of the source files.

## Code scaffolding

Angular CLI includes powerful code scaffolding tools. To generate a new component, run:

```bash
ng generate component component-name
```

For a complete list of available schematics (such as `components`, `directives`, or `pipes`), run:

```bash
ng generate --help
```

## Building

To build the project run:

```bash
ng build
```

This will compile your project and store the build artifacts in the `dist/` directory. By default, the production build optimizes your application for performance and speed.

## Running unit tests

To execute unit tests with the [Karma](https://karma-runner.github.io) test runner, use the following command:

```bash
ng test
```

## Running end-to-end tests

For end-to-end (e2e) testing, run:

```bash
ng e2e
```

Angular CLI does not come with an end-to-end testing framework by default. You can choose one that suits your needs.

## Additional Resources

For more information on using the Angular CLI, including detailed command references, visit the [Angular CLI Overview and Command Reference](https://angular.dev/tools/cli) page.
