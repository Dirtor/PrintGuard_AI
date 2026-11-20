# PrintGuard AI Technical Snapshot

This snapshot records an earlier deployed version of PrintGuard AI. The maintained application and deployment workflow live in `printguard-ai/` and `.github/workflows/`.

- `website/` contains the bilingual Next.js interface and reports, with the application media needed by those screens.
- `api-reference/` contains the corresponding Python API source for reference. It depends on shared packages and trained models and is not a standalone backend.

From `website/`, run `npm ci` and `PRINTGUARD_STATIC_EXPORT=1 NEXT_PUBLIC_API_BASE_URL= npm run build`. Serve the exported site and API from the same origin for upload and prediction.
