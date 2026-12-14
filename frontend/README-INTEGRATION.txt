BriefReady frontend — Ollama / OpenRouter backend integration
Local: npm install; npm run dev. Start the updated FastAPI backend on port 8000.
Production: set VITE_API_BASE_URL to the deployed HTTPS backend URL before npm run build. If frontend and API share an origin, leave it unset. Configure backend CORS for the frontend origin.
No AI API keys belong in frontend configuration.
Use a new project for live analysis; existing requirements are protected by the backend.
Settings shows configuration, not model connectivity. Test live analysis separately.
