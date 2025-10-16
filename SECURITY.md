# Security Policy

We take security seriously. If you believe you have found a vulnerability in OpenMcpHub, please follow the steps below.

## Reporting a Vulnerability
- Do not open a public GitHub issue for security reports
- Email the maintainers at: security@placeholder.local (replace with real address)
- Include details to reproduce the issue and any potential impact
- We will acknowledge receipt within 5 business days

## Supported Versions
We aim to support the latest `main` branch. Security fixes will be backported on a best-effort basis.

## Handling Sensitive Data
- Do not commit secrets (API keys, passwords, connection strings)
- Use environment variables, secret managers (e.g., Azure Key Vault), or CI secrets

## Patching Process
- We will investigate, assign a severity, and create a private fix branch if needed
- After a fix is validated, we will publish a release and credit the reporter if desired

Thank you for helping keep OpenMcpHub secure.
