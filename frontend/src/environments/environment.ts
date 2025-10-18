export const environment = {
  production: false,
  apiUrl: 'http://localhost:8000/api/v1',
  version: '2.0.0',
  devMockAdmin: false,
  msalConfig: {
    auth: {
      clientId: 'your-azure-ad-client-id', // Replace with your Azure AD app registration client ID
      authority: 'https://login.microsoftonline.com/your-tenant-id', // Replace with your tenant ID
      redirectUri: 'http://localhost:4200',
    },
    cache: {
      cacheLocation: 'localStorage',
      storeAuthStateInCookie: false,
    }
  },
  // Scopes for acquiring tokens
  apiAuthScopes: ['api://your-backend-app-id/user.read'], // Replace with your exposed API scope
  graphScopes: ['User.Read'],
  graphMeUri: 'https://graph.microsoft.com/v1.0/me'
};