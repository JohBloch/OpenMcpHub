export const environment = {
  production: true,
  apiUrl: '/api/v1', // Relative URL for production (served by same domain)
  version: '2.0.0',
  msalConfig: {
    auth: {
      clientId: 'your-azure-ad-client-id', // Replace with your Azure AD app registration client ID
      authority: 'https://login.microsoftonline.com/your-tenant-id', // Replace with your tenant ID
      redirectUri: 'https://your-production-domain.com',
    },
    cache: {
      cacheLocation: 'localStorage',
      storeAuthStateInCookie: true, // Use cookies in production for better security
    }
  },
  apiAuthScopes: ['api://your-backend-app-id/user.read'],
  graphScopes: ['User.Read'],
  graphMeUri: 'https://graph.microsoft.com/v1.0/me'
};