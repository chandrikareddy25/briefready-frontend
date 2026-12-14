# BriefReady backend — AI update

Use a new folder, not an overwrite of your existing project. This archive excludes the original database and reports for privacy. Keep your original backup. Existing frontend is not included or modified.

PowerShell from backend root:

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --reload
```

Ensure Ollama is running and qwen3:4b is installed. Database initializes at startup. Create a fresh project for analysis; repeated analysis on projects with existing requirements is intentionally blocked to preserve history. Source quotations are validated as exact substrings, not semantic entailment. Existing sample engine remains only for legacy scripts/tests, not runtime analysis. Legacy scripts are not a verified test suite.

For cloud hosting set AI_PROVIDER=openrouter, OPENROUTER_API_KEY privately, OPENROUTER_MODEL to a verified free model ID (or openrouter/free), optionally OPENROUTER_FALLBACK_MODEL=openrouter/free, and CORS_ORIGINS to the deployed frontend origin. Use persistent storage for SQLite and secure access before publishing. Free provider availability is not guaranteed. Frontend API base URL must be configured separately. No live provider tests performed here.

Offline test: python test_ai_service.py
