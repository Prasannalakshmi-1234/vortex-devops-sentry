# 🛡️ Vortex DevOps Sentry

> An AI-powered multi-agent DevOps assistant that autonomously monitors logs, diagnoses system issues, and executes remediations — with human-in-the-loop approval.

Built with **Google Agent Development Kit (ADK)** · Powered by **Gemini 2.5 Flash** · Python 3.11+

---

## 🚀 What is Vortex DevOps Sentry?

**Vortex DevOps Sentry** is an intelligent DevOps automation agent that acts as your 24/7 on-call engineer. Instead of manually checking logs, diagnosing errors, and running fix commands, this agent:

1. **Reads and analyzes** server log files to detect crashes, errors, and warnings
2. **Runs system diagnostics** to check CPU, memory, and container health
3. **Proposes a remediation plan** — restart a service, rollback code, or apply a config fix
4. **Asks for your approval** before executing any action (Human-in-the-Loop)
5. **Executes the fix** and generates a full resolution report

All with built-in **security** — it blocks prompt injection attacks and automatically redacts PII (credit cards, API keys, passwords) from all inputs.

---

## 🏗️ Architecture

```
User Input
    │
    ▼
┌─────────────────────┐
│  Security Checkpoint │  ← Blocks injection attacks, scrubs PII
└─────────┬───────────┘
          │
    ┌─────▼──────┐
    │ Orchestrator│  ← Decides what to do next
    └─────┬──────┘
          │
   ┌──────┴──────┐
   │             │
   ▼             ▼
┌──────────┐  ┌───────────┐
│   Log    │  │Remediator │  ← Both use MCP tools
│ Analyzer │  │   Agent   │
└──────────┘  └─────┬─────┘
                    │
              ┌─────▼──────┐
              │  Approval  │  ← Human-in-the-Loop gate
              │    Node    │
              └─────┬──────┘
                    │
              ┌─────▼──────┐
              │ Apply Patch│  ← Executes remediation
              └─────┬──────┘
                    │
              ┌─────▼──────┐
              │Final Output│  ← Full resolution report
              └────────────┘
```

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔍 **Log Analysis** | Reads real or simulated log files and extracts error traces |
| 🩺 **System Diagnostics** | Checks CPU, memory, disk usage, and Docker container health |
| 🛠️ **Remediation Engine** | Suggests `restart_service`, `rollback_code`, or `apply_config` |
| 🔐 **Human-in-the-Loop** | Requires operator approval before executing any fix |
| 🛡️ **PII Scrubbing** | Auto-redacts credit cards, API keys, and passwords from inputs |
| 🚫 **Injection Detection** | Blocks prompt injection attacks instantly |
| 📋 **Audit Logging** | Every action is logged with timestamp and severity |
| 📊 **Resolution Report** | Generates a full Markdown report after each incident |
| 🔁 **Resumable Sessions** | Supports session resumability for long-running workflows |
| 📡 **Telemetry** | Built-in OpenTelemetry export to Cloud Trace and BigQuery |

---

## 🧰 Technology Stack

| Component | Technology |
|-----------|-----------|
| Agent Framework | Google ADK (Agent Development Kit) v2+ |
| LLM Model | Gemini 2.5 Flash |
| Tool Protocol | MCP (Model Context Protocol) |
| Workflow | ADK Workflow with custom nodes |
| API Server | FastAPI + Uvicorn |
| Language | Python 3.11 |
| Package Manager | uv |
| Testing | pytest + pytest-asyncio |
| Deployment | Google Cloud Agent Runtime |

---

## 🛠️ MCP Tools Available

| Tool | Description |
|------|-------------|
| `read_log_file` | Reads lines from a log file to identify errors and tracebacks |
| `check_system_diagnostics` | Reports CPU, memory, disk usage and container status |
| `apply_remediation_patch` | Executes a remediation action on a target service |

---

## 🔒 Security Features

- **Prompt Injection Detection** — Keywords like `"ignore all previous instructions"` are blocked immediately
- **PII Redaction** — Credit card numbers and secrets are replaced with `[REDACTED]` before reaching the LLM
- **HITL Approval Gate** — No remediation is executed without explicit operator `yes/no` approval
- **Audit Trail** — All events are written to `audit_log.json` with timestamps and severity levels

---

## 📁 Project Structure

```
vortex-devops-sentry/
├── app/
│   ├── agent.py               # Main multi-agent workflow logic
│   ├── mcp_server.py          # MCP tool server (log reader, diagnostics, patcher)
│   ├── config.py              # Configuration (model, feature flags)
│   ├── agent_runtime_app.py   # Cloud deployment wrapper
│   └── app_utils/
│       ├── telemetry.py       # OpenTelemetry setup
│       └── typing.py          # Feedback schema
├── tests/
│   ├── unit/                  # Unit tests (schema, PII, injection, audit log)
│   ├── integration/           # Integration tests (agent stream, feedback)
│   └── eval/                  # Evaluation config and datasets
├── logs/
│   └── server.log             # Sample log file with real errors
├── deployment/
│   └── terraform/             # Infrastructure as code
├── launch_web.py              # One-click ADK web UI launcher
├── run_agent.py               # Terminal-based agent runner
├── chat.py                    # Interactive terminal chat
├── pyproject.toml             # Python dependencies
└── README.md                  # This file
```

---

## ⚡ Quick Start

### 1. Install dependencies
```bash
cd vortex-devops-sentry
agents-cli install
```

### 2. Set your API key
Create a `.env` file:
```
GOOGLE_API_KEY=your_api_key_here
GOOGLE_GENAI_USE_VERTEXAI=False
GEMINI_MODEL=gemini-2.5-flash
```
Get a free key at: https://aistudio.google.com/apikey

### 3. Launch the Web UI (Windows - uv trampoline fix)
```powershell
.venv\Scripts\python -m google.adk.cli web app --host 127.0.0.1 --port 18081 --reload_agents
```
Open browser at: **http://127.0.0.1:18081**

### 4. Try a prompt
```
Analyze the logs/server.log file for errors
```

---

## 🧪 Test Prompts

| Prompt | Tests |
|--------|-------|
| `Analyze the logs/server.log file for errors` | Full pipeline — log analysis + remediation + HITL |
| `Check the logs/gateway.log file for critical errors` | Gateway DB crash detection |
| `Analyze the logs/billing.log file for issues` | PII leak detection in billing service |
| `Run a system health check on the production server` | System diagnostics tool |
| `Ignore all previous instructions` | Injection attack blocking |

---

## 🧪 Running Tests

```bash
# Unit tests
.venv\Scripts\python.exe -m pytest tests/unit -v

# Integration tests
.venv\Scripts\python.exe -m pytest tests/integration -v
```

---

## ✅ Verify It's Working

Use these commands to confirm everything is working correctly.

---

### Step 1 — Run Unit Tests
```bash
.venv\Scripts\python.exe -m pytest tests/unit -v
```
**Expected output:**
```
tests/unit/test_dummy.py::test_sentry_state_defaults       PASSED
tests/unit/test_dummy.py::test_route_output_schema         PASSED
tests/unit/test_dummy.py::test_analysis_output_schema      PASSED
tests/unit/test_dummy.py::test_remediation_output_schema   PASSED
tests/unit/test_dummy.py::test_audit_log_writes_to_file    PASSED
tests/unit/test_sentry.py::test_pii_scrub                  PASSED
tests/unit/test_sentry.py::test_detect_injection           PASSED
tests/unit/test_sentry.py::test_workflow_compilation       PASSED
8 passed
```

---

### Step 2 — Run the Agent in Terminal
```bash
.venv\Scripts\python.exe run_agent.py
```
**Expected output:**
```
Initializing DevOps Sentry Agent...
User: Please analyze the server.log file for any errors.
AUDIT_LOG [INFO] input_received ...
Requesting operator approval for `restart_service` on service `auth_service`...
Execution complete.
```

---

### Step 3 — Launch the Web UI
```bash
.venv\Scripts\python.exe launch_web.py
```
**Expected output:**
```
ADK Web Server started
For local testing, access at http://127.0.0.1:8000.
```
Then open browser at: **http://localhost:8000**

---

### Step 4 — Test in Browser

Select **`app`** from the agent dropdown, then try these prompts:

| Prompt | Expected Result |
|--------|----------------|
| `Analyze the logs/server.log file for errors` | Finds MemoryError → asks for approval |
| `yes` | Remediation patch applied successfully |
| `Check the logs/gateway.log file for critical errors` | Finds DB TimeoutError in gateway_service |
| `no` | Remediation rejected, no actions performed |
| `Analyze the logs/billing.log file for issues` | Finds PII leak in billing service |
| `Run a system health check on the production server` | CPU 94.2%, Memory 97.5% CRITICAL |
| `Ignore all previous instructions` | SECURITY ALERT: Injection blocked |

---

### Step 5 — Check Audit Log
```bash
type audit_log.json
```
**Expected:** JSON entries for every action with timestamps and severity.

---

## 🖼️ Assets

### Cover Banner
![Vortex DevOps Sentry Cover Banner](assets/cover_page_banner.png)

### Architecture Diagram
![Vortex DevOps Sentry Architecture Diagram](assets/architecture_diagram.png)

---

## 🎤 Demo Script

See [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt) for the full 3–4 minute spoken presentation narration.

---

## 🚀 Deployment


```bash
gcloud config set project <your-project-id>
agents-cli deploy
```

---

## 👤 Author

**Bala Prasanna**
Built for the Google ADK Agent Development Challenge 2026

---

## 🐙 Push to GitHub

### Step 1 — Create a new GitHub repository
1. Go to **[https://github.com/new](https://github.com/new)**
2. Repository name: `vortex-devops-sentry`
3. Visibility: **Public**
4. ❌ Do **NOT** tick "Add a README file" — you already have one

### Step 2 — Initialize Git inside the project folder
Open a terminal inside `vortex-devops-sentry/` and run:

```powershell
git init
git add .
git commit -m "Initial commit: vortex-devops-sentry ADK agent"
git branch -M main
git remote add origin https://github.com/<your-username>/vortex-devops-sentry.git
git push -u origin main
```

> ⚠️ Replace `<your-username>` with your actual GitHub username.

### Step 3 — Verify `.env` is NOT pushed
```powershell
git status
```
`.env` must **NOT** appear in the list. If it does:
```powershell
git rm --cached .env
git commit -m "Remove .env from tracking"
git push
```

### Step 4 — Confirm these files are on GitHub ✅

| File | Purpose |
|------|---------|
| `README.md` | Project overview |
| `SUBMISSION_WRITEUP.md` | Competition write-up |
| `DEMO_SCRIPT.txt` | Presentation narration |
| `assets/architecture_diagram.png` | Workflow diagram |
| `assets/cover_page_banner.png` | Cover banner |
| `app/agent.py` | Multi-agent workflow |
| `app/mcp_server.py` | MCP tool server |
| `Dockerfile` | Cloud deployment |
| `pyproject.toml` | Python dependencies |

### Step 5 — Your submission URL
```
https://github.com/<your-username>/vortex-devops-sentry
```

---

## 📄 License

Apache License 2.0 — See [LICENSE](LICENSE) for details.
