# Run JARVIS components manually on Windows

## Everyday development

1. In VS Code, open [JarvisApplication.java](backend/src/main/java/com/jarvis/JarvisApplication.java) and click **Run** above `main()`. Use JDK 21. Java loads the project [environment settings](.env.example), starts PostgreSQL and Ollama if needed, and starts the backend on port **18080**.
2. In a PowerShell terminal, run the following two lines. The first selects the React project. The second starts Vite with live updates.

   ```powershell
   cd D:\Jarvis\jarvis-ai\frontend
   npm run dev
   ```

3. Open [JARVIS in your browser](http://127.0.0.1:5173). Leave Java and Vite running.

That covers chat and coding. Start the optional Python programs below only for the features you use. Each command block assumes a fresh PowerShell terminal. Keep a separate terminal open for each foreground server.

## Start everything individually

For separate logs and manual control, start PostgreSQL and Ollama **before** Java. Java checks the local ports and reuses existing listeners. Skip any service that's already running.

### 1. PostgreSQL database · 5432

```powershell
Get-Service -Name postgresql-x64-18
```

This shows the Windows service state. If it says **Stopped**, run the following in an administrator PowerShell window.

```powershell
Start-Service -Name postgresql-x64-18
```

This starts the installed PostgreSQL 18 service in the background. You can close this terminal. pgAdmin is optional. Java's automatic start uses this same service for a local database on port 5432. Windows may ask for administrator permission.

After Java starts, open [database status](http://127.0.0.1:18080/api/v1/database/status). Both `configured` and `ready` should be true. This check exercises the JARVIS database schema as well as the connection.

### 2. Ollama model server · 11434

```powershell
ollama serve
```

This starts the local model API in the foreground. Check [Ollama's version](http://127.0.0.1:11434/api/version) before starting another copy. If it returns a version, the server is already up.

In another terminal, check which models are installed.

```powershell
ollama list
```

Run only the lines for missing models. These download the project defaults to local storage.

```powershell
ollama pull qwen3:1.7b
ollama pull all-minilm:22m
```

- `qwen3:1.7b` generates chat replies.
- `all-minilm:22m` converts text into vectors for document retrieval.

If you changed `JARVIS_CHAT_MODEL` or `JARVIS_EMBEDDING_MODEL`, use those names instead. Java calls the API directly. You can skip `ollama run`, which opens an interactive model session.

### 3. Java backend · 18080

Choose **one** launch method. All three run the same Java entry point.

**VS Code** — Click **Run** above `main()` in [JarvisApplication.java](backend/src/main/java/com/jarvis/JarvisApplication.java). Set the working directory to the project root or its `backend` folder so Java finds the root `.env`.

**Maven** — Run the current Java source with Spring Boot.

```powershell
cd D:\Jarvis\jarvis-ai\backend
mvn spring-boot:run
```

Maven compiles the project and starts the backend. If test compilation blocks startup with a missing `GroundedResearch.referencePassages` method, this development command skips test compilation and execution for this run only.

```powershell
cd D:\Jarvis\jarvis-ai\backend
mvn "-Dmaven.test.skip=true" spring-boot:run
```

**Built JAR** — Start the last packaged backend with Java 21.

```powershell
cd D:\Jarvis\jarvis-ai
& 'D:\Tools\jdk-21\bin\java.exe' -jar .\backend\target\jarvis-backend-0.1.0-SNAPSHOT.jar
```

The JAR uses the code bundled at build time. To create or refresh it, run `mvn package` from the `backend` folder. To refresh the bundled UI too, run `npm run build` from `frontend` **before** packaging. That command creates the production UI files in `frontend\dist`.

**What Java starts automatically**

- Reads `D:\Jarvis\jarvis-ai\.env` for `JARVIS_*` and `OLLAMA_BASE_URL` defaults. Existing environment variables take priority. Restart Java after editing the file.
- On Windows, checks the configured local PostgreSQL and Ollama ports. If needed, it requests a PostgreSQL service start and launches `ollama serve`. It leaves remote services alone.
- Starts the HTTP API and checks the database. Look for `PostgreSQL connection and JARVIS database check succeeded.` The backend can stay online even if that check fails.

Check [backend health](http://127.0.0.1:18080/api/v1/health/live) and [model health](http://127.0.0.1:18080/api/v1/health/model) separately. If the database check fails, verify `JARVIS_DB_URL`, `JARVIS_DB_USER` and `JARVIS_DB_PASSWORD` locally and check the [database setup guide](database/README.md).

### 4. React frontend · 5173

```powershell
cd D:\Jarvis\jarvis-ai\frontend
npm run dev
```

Vite serves [the development UI](http://127.0.0.1:5173) and forwards `/api` requests to Java on port 18080. If the page loads but chat fails, check the backend and model health links above.

If dependencies are missing, run `npm ci` in `frontend` once to install the versions in the lockfile. If PowerShell blocks `npm.ps1`, use `npm.cmd run dev`.

**Desktop coding window** — With Vite running, this opens the coding view in a separate Edge window using the same backend.

```powershell
Start-Process msedge.exe -ArgumentList '--app=http://127.0.0.1:5173/#coding'
```

If the backend includes a packaged UI, you can also open [the bundled UI](http://127.0.0.1:18080/) without running Vite.

## Optional Python components

These commands call each virtual environment's Python executable directly. No activation step is needed. Run them from the project root so relative data paths resolve correctly.

### 5. Media Studio · 18089

```powershell
cd D:\Jarvis\jarvis-ai
.\.venv-media\Scripts\python.exe .\scripts\media_studio_server.py
```

Starts the FastAPI server for image, video and audio generation using the media environment. Check [Media Studio health](http://127.0.0.1:18089/health) for server and GPU status. The script listens on all network interfaces. For local-only use, run this alternative **instead** from the project root.

```powershell
cd D:\Jarvis\jarvis-ai
.\.venv-media\Scripts\python.exe -m uvicorn media_studio_server:app --app-dir scripts --host 127.0.0.1 --port 18089
```

### 6. Voice cloning · 18088

```powershell
cd D:\Jarvis\jarvis-ai
.\.venv\Scripts\python.exe .\scripts\voice_clone_server.py --port 18088
```

Starts the dedicated voice synthesis server. The `--port` argument selects the local port. Check [voice server health](http://127.0.0.1:18088/health).

### 7. Hey Jarvis wake word · system tray

```powershell
cd D:\Jarvis\jarvis-ai
.\.venv\Scripts\python.exe .\scripts\tray_wakeword.py --port 18080 --dev
```

Starts a microphone listener and tray icon. Here `--port 18080` points to the running Java backend. The listener does not open a second backend. The `--dev` flag opens the Vite UI on wake. Omit it to use the bundled UI. Check for the tray icon and say **Hey Jarvis**.

## Stop components

- Use **Stop** in VS Code for Java or **Ctrl+C** in the terminal running a foreground process. Closing the browser only closes the UI.
- Exit the wake-word listener from its tray menu. Stop any manually started Ollama server in its own terminal.
- Java does not explicitly shut down PostgreSQL or Ollama on exit. Check whether other applications use them before stopping shared services.
- If you need to stop the database, `Stop-Service -Name postgresql-x64-18` in administrator PowerShell stops the Windows service and disconnects its clients.
