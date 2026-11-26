# AR BOSS AI – Mobile-friendly Web App

## Features
- Hindi-first chat interface, designed for mobile
- AR BOSS / AR HUKUM priority wording in system prompt
- Explicit long-term memory commands: `याद रखो: ...`, `मेरी यादें`, `मेरी यादें मिटाओ`
- SQLite chat history and memory
- Optional owner PIN
- Installable-style mobile web UI

## Configure
Set environment variables in your host's Secrets / Variables:
- `API_BASE_URL`: OpenAI-compatible API base URL
- `API_KEY`: provider key
- `AI_MODEL`: model name supported by that provider
- `AR_OWNER_PIN`: optional private PIN
- `APP_SECRET`: random long secret
- `DB_PATH`: persistent disk path, if provided by host

This app is only the interface + memory backend. It does not bundle an AI model.
For local Ollama: `API_BASE_URL=http://localhost:11434/v1`, `API_KEY=ollama`,
`AI_MODEL=qwen2.5:3b`.

## Run locally
```bash
pip install -r requirements.txt
python app.py
```

## Deploy
Deploy as a Python web service with `gunicorn app:APP`. Add all secrets in the host dashboard, never in GitHub.
Free services may sleep, have limited compute, and may erase local SQLite files on restart. Use a persistent disk or external database for durable memory.
