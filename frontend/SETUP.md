# OpenMcpUI - Development Setup

## Quick Start Guide

### 1. Prerequisites
- Node.js 18+ (https://nodejs.org/)
- npm (comes with Node.js)

### 2. Installation
```bash
cd frontend
npm install
```

### 3. Development Server
```bash
npm start
```
Application will be available at: http://localhost:4200

### 4. Login Options
The application provides two authentication methods:

#### Azure AD Tab
- Click "Sign in with Azure AD" 
- Requires Azure AD configuration (see main README)
- For development, you can skip this and use Basic Auth

#### Basic Auth Tab  
- Use any email/password for testing
- Example: admin@test.com / password123
- This is a mock authentication for development

### 5. Project Structure
```
frontend/
├── src/app/
│   ├── core/           # Core services (auth, guards, interceptors)
│   ├── features/       # Feature components (auth, dashboard)
│   ├── shared/         # Shared components
│   ├── layout/         # Layout components
│   └── environments/   # Environment configs
```

### 6. Key Features Implemented
- ✅ Modern Angular 20+ with standalone components
- ✅ Angular Material design system
- ✅ Azure AD/MSAL integration ready
- ✅ Basic authentication fallback
- ✅ Route guards and interceptors
- ✅ Group-based authorization framework
- ✅ Responsive Material Design UI
- ✅ TypeScript with strict mode
- ✅ SCSS styling
- ✅ SSR (Server-Side Rendering) enabled

### 7. Next Steps
1. Configure Azure AD (optional):
   - Update `src/environments/environment.ts`
   - Add your client ID and tenant ID
   
2. Connect to your backend API:
   - Update `apiUrl` in environment files
   - Implement backend auth endpoints

3. Customize UI:
   - Modify components in `src/app/features/`
   - Update themes in `src/styles.scss`

### 8. Build for Production
```bash
npm run build
```

The application is ready for development and production deployment!