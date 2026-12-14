# BriefReady frontend deployment

This folder is the React + TypeScript + Vite frontend prepared for Vercel.

## Vercel project settings
- Framework preset: Vite
- Root directory: `frontend` (if this folder is inside the full repository)
  - If this folder is the repository root, use `.`
- Build command: `npm run build`
- Output directory: `dist`
- Install command: `npm install`

## Environment variable
Set `VITE_API_BASE_URL` to the public FastAPI base URL once the backend is deployed.
Do not put OpenRouter API keys or other secrets in any `VITE_` variable: Vite exposes these values in browser code.

Until a real backend URL is available, this frontend can be deployed as a visual preview only; project operations, AI analysis, uploads, verification and reports require the FastAPI backend.

## AI architecture
OpenRouter hosts the cloud model; it is called by the FastAPI backend. Keep `OPENROUTER_API_KEY` and model configuration on the backend only. The frontend must never call OpenRouter directly with a private API key.
