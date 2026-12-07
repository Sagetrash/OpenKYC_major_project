# Deploying OpenKYC (free tier)

| Part     | Host                          | Notes                                   |
|----------|-------------------------------|-----------------------------------------|
| Database | Neon Postgres                 | via `DATABASE_URL`                      |
| Backend  | Hugging Face Space (Docker)   | listens on port 7860, runs as uid 1000  |
| Frontend | Vercel (static SPA)           | root directory `frontend`               |

Free-tier limits change. Check each provider's current free-tier limits before relying on them.

## 1. Neon (database)

1. Sign up at <https://neon.tech> and create a project (any region close to your Space).
2. On the project dashboard click **Connect**, enable **Connection pooling**, and copy the connection string. It looks like
   `postgresql://user:pass@ep-xxx-pooler.region.aws.neon.tech/neondb?sslmode=require`.
3. Keep it for step 2. The backend rewrites `postgres://` / `postgresql://` to `postgresql+psycopg://` automatically.

## 2. Hugging Face Space (backend)

### 2.1 Create the Space

1. <https://huggingface.co/new-space>: pick the **Docker** SDK, template **Blank**, hardware **CPU basic (free)**. Note the URL: `https://huggingface.co/spaces/<user>/<space>`.
2. Your public API URL will be `https://<user>-<space>.hf.space` (lowercase, underscores become hyphens).

### 2.2 Space README (required)

The Space repo root must contain a `README.md` with this front-matter (the repo's own `README.md` is not used because only `backend/` is pushed):

```yaml
---
title: OpenKYC Backend
emoji: 🪪
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---
```

Create `backend/README.md` containing exactly that block (plus any text you like). It is ignored by the Docker build.

### 2.3 Git LFS for the models

Hugging Face rejects files over 10 MB unless they use Git LFS, and the ONNX models are about 117 MB. From the Space clone (or the place you push from):

```bash
git lfs install
git lfs track "*.onnx" "*.bin"
git add .gitattributes
```

Make sure `.gitattributes` is committed **before** the model files are committed. If they were already committed without LFS, run `git lfs migrate import --include="*.onnx,*.bin" --everything` first.

### 2.4 Push `backend/` as the Space root

Pick one of the three options. Authenticate with a Hugging Face **access token (write)** as the password when asked: <https://huggingface.co/settings/tokens>.

**Option A: separate clone of the Space (simplest to understand)**

```bash
git clone https://huggingface.co/spaces/<user>/<space> hf-space
cd hf-space
rsync -a --delete --exclude .git --exclude .venv --exclude .env --exclude '__pycache__' --exclude '*.db' ../backend/ ./
git lfs track "*.onnx" "*.bin"
git add -A && git commit -m "Deploy backend" && git push
```

Save the `rsync` line as `deploy-hf.sh` next to the clone to redeploy with one command. If `rsync` is not available, copy `Dockerfile`, `.dockerignore`, `pyproject.toml`, `uv.lock`, `.python-version`, `README.md` and `src/` by hand.

**Option B: `git subtree push` from the monorepo**

```bash
git remote add space https://huggingface.co/spaces/<user>/<space>
git subtree push --prefix backend space main
```

This needs `backend/README.md` (2.2) and `.gitattributes` with the LFS rules (2.3) to be committed inside `backend/`. If the push is rejected as non-fast-forward (the Space starts with an initial commit), use `git push space $(git subtree split --prefix backend):main --force`.

**Option C: upload through the website**: Space page, **Files**, **Add file**, upload `backend/` contents. Fine for a first try; the web UI handles LFS for large files.

### 2.5 Secrets

Space **Settings > Variables and secrets**:

| Name              | Kind     | Value                                                    |
|-------------------|----------|----------------------------------------------------------|
| `GEMINI_API_KEY`  | Secret   | your Gemini key                                          |
| `DATABASE_URL`    | Secret   | Neon pooled connection string                            |
| `CORS_ORIGINS`    | Variable | your Vercel URL (set in step 4)                          |
| `ENVIRONMENT`     | Variable | `production`                                             |

Optional: `OCR_MODEL_NAME`, `CALL_MODEL_NAME`, `FACE_REC_THRESHOLD`, `VOICE_REC_THRESHOLD` (see `backend/.env.example`). The Space rebuilds on every push; the first build takes several minutes.

## 3. Vercel (frontend)

1. <https://vercel.com/new>, import the GitHub repo.
2. Set **Root Directory** to `frontend`. `frontend/vercel.json` supplies the install/build/output settings (`bun install`, `bun run build`, `dist`) and the SPA rewrite.
3. Add environment variable `VITE_API_BASE_URL=https://<user>-<space>.hf.space` (no trailing slash). It is baked in at build time, so redeploy after changing it.
4. Deploy and note the URL, e.g. `https://openkyc.vercel.app`.

## 4. Connect CORS

In the Space settings set `CORS_ORIGINS=https://openkyc.vercel.app` (comma-separate multiple origins, no trailing slashes; add custom domains or preview URLs you use). Then **Settings > Restart this Space** (or **Factory rebuild**) so the new value is read.

## 5. Verify

- `https://<user>-<space>.hf.space/health` returns `{"status":200,...}`.
- `https://<user>-<space>.hf.space/docs` shows the Swagger UI.
- Open the Vercel URL and run a verification. Browsers only allow camera and microphone on **HTTPS** (or localhost), so the prompt appears on Vercel but not over plain `http://` on another host.
- Browser dev tools, Network tab: API calls go to the `hf.space` host and return 2xx with no CORS errors.

## Local Docker run

```bash
docker build -t openkyc-backend backend
docker run -p 7860:7860 --env-file backend/.env openkyc-backend
# then open http://localhost:7860/health
```

Without a `.env`, pass `-e DATABASE_URL=sqlite:////tmp/t.db` for a throwaway SQLite database inside the container.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Browser console: "blocked by CORS policy" | `CORS_ORIGINS` missing the exact Vercel origin (scheme + host, no trailing slash), or the Space was not restarted after changing it. |
| First request takes 30 s or more | Free Spaces sleep after inactivity and must wake and rebuild their container. Open `/health` first to wake it. Check the current free-tier limits. |
| First DB query slow or errors once | Neon free compute suspends when idle and resumes on the first connection (about a second or more). Retry; use the pooled string with `sslmode=require`. |
| Camera/mic prompt never appears, or "Permission denied" | Page not on HTTPS, or the permission was blocked in the browser's site settings. Reset the site permission and reload. `vercel.json` already sends `Permissions-Policy: camera=(self), microphone=(self)`. |
| 413 or upload fails on large files | Proxy or request size limits (Hugging Face/Vercel/uvicorn). Reduce image size or audio length on the client; check each provider's current limits. |
| Space build fails or is killed (OOM) | Build memory is limited on free hardware. Check the build log. Make sure `.dockerignore` excludes `.venv`, and that `uv.lock` is committed so `uv sync --frozen` does not resolve from scratch. |
| Push rejected: "files larger than 10 MB" | LFS rules were not committed before the models (see 2.3). |
| Space shows "Missing configuration in README" | Front-matter block missing from the Space root `README.md` (see 2.2). |
| Frontend calls hit Vercel itself (404) | `VITE_API_BASE_URL` not set at build time; set it and redeploy. |
