# evma backend

Open the repository root in VS Code. In PowerShell use the backend directory.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.setup_local
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

On first setup start local PostgreSQL on port 5432. The setup script prompts for the local postgres password and creates evma_local, evma_sprint, and a private backend/.env. Let the script generate .env automatically. Keep it outside Git. Run setup again when numbered SQL migrations are added. Keep the original migration filenames. Tests create and remove a temporary volunteer in the local development database.

For subsequent starts run only the last command from backend. Visit http://127.0.0.1:8000/docs or /health. Select backend/.venv/Scripts/python.exe in VS Code.
