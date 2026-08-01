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

## 2. Exposed Credential Follow-Up

The obsolete Java snippet containing a hardcoded Google OAuth bearer token has
been removed from the current tree. The token must still be considered exposed
because earlier Git commits retain the file.

Required follow-up:

1. The token owner must revoke or rotate the exposed token in Google.
2. New credentials must come from environment variables, application default
   credentials, or a managed secret store.
3. History rewriting, if required, must be handled as a separate coordinated
   operation because every collaborator would need to rebase or clone again.
4. Secret scanning should remain enabled for future pushes.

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
