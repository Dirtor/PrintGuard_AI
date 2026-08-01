### Task 0: Sync production source into local workspace

**Files:**
- Create/populate: full tree under `/Users/minnie/Desktop/WAICY/printguard-ai/` (currently docs-only)
- Preserve: `docs/superpowers/**`

**Interfaces:**
- Consumes: SSH access to `root@47.84.225.91:/opt/printguard-ai`
- Produces: Local editable copy matching prod layout (`apps/`, `services/`, `deploy/`, `scripts/`, …)

- [ ] **Step 1: Inventory remote tree (no password in git/docs)**

```bash
ssh root@47.84.225.91 'find /opt/printguard-ai -maxdepth 3 -type f | head -80'
ssh root@47.84.225.91 'rg -n "PredictRequest|def predict|PrintParams|material" /opt/printguard-ai/services /opt/printguard-ai/apps --glob "!**/node_modules/**" | head -60'
```

- [ ] **Step 2: Rsync code locally (exclude bulky runtime data if needed)**

```bash
rsync -avz --exclude '.git' --exclude 'storage/uploads' --exclude '**/node_modules' \
  --exclude 'storage/models/*.joblib' \
  root@47.84.225.91:/opt/printguard-ai/ \
  /Users/minnie/Desktop/WAICY/printguard-ai/
```

Note: Keep existing local `docs/superpowers/` (rsync may overwrite — if conflict, re-copy the two design/plan files from backup or this conversation).

- [ ] **Step 3: Record exact paths for later tasks**

Write into the plan notes or a short `docs/superpowers/plans/PATHS.md`:

```text
predict_handler: <path>
schemas: <path>
web_page: <path>
requirements: <path>
```

- [ ] **Step 4: Commit sync baseline (if git init needed)**

```bash
cd /Users/minnie/Desktop/WAICY/printguard-ai
git status
# if no git yet: git init && git add -A && git commit -m "chore: sync printguard-ai from production host"
```

---

