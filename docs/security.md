# Security Notes

## 1. Secrets

Do not commit tokens, API keys, OAuth access tokens, cloud credentials, or service account files.

Use environment variables for local development:

```text
GOOGLE_APPLICATION_CREDENTIALS=
DATABASE_URL=
REDIS_URL=
OBJECT_STORAGE_ENDPOINT=
OBJECT_STORAGE_ACCESS_KEY=
OBJECT_STORAGE_SECRET_KEY=
```

Production deployments should use a managed secret store.

## 2. Existing Credential Risk

The current repository contains a Java snippet with a hardcoded Google OAuth token in the file named `PrintGuard AI`. That token should be considered exposed.

Recommended action:

1. Revoke the exposed token in Google Cloud.
2. Replace hardcoded credentials with environment variables or application default credentials.
3. Remove secrets from future commits.
4. If the repository must be public, consider rewriting history after rotating the secret.

## 3. File Upload Safety

The MVP accepts STL and G-code uploads. Future monitoring features may also accept image uploads. The backend should:

- Validate file extension and MIME type where possible
- Enforce maximum file size
- Store uploads outside the application source tree
- Generate server-side file names
- Avoid executing uploaded files
- Treat G-code as untrusted text input
- Keep uploaded files and generated reports outside the application source tree

## 4. Model and Dataset Safety

Training datasets may include file names, printer profiles, or notes from users. Before sharing datasets:

- Remove personal names and paths
- Remove machine-specific credentials
- Keep labels and features needed for research
- Document dataset source and consent assumptions

## 5. API Safety

The MVP can start without user accounts if it is local-only. If deployed publicly, add:

- Authentication
- Request rate limits
- Upload size limits
- Job ownership checks
- CORS restrictions
