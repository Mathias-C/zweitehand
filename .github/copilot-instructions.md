# Zweitehand - AI Agent Instructions

## Project Overview

Zweitehand is a **marketplace listing automation platform** that uses browser automation (Selenium) to publish product listings to eBay Kleinanzeigen and Vinted. The system consists of a FastAPI backend, React frontend, and Selenium-based automation modules, all containerized with Docker.

**Core Philosophy**: Safety-first automation with visual feedback. The default mode runs ChromeDriver on the host machine (not in a container) so users can watch the browser in real-time, handle CAPTCHAs, and verify actions before submission.

## Architecture & Data Flow

### High-Level Flow
1. User uploads image + description via React frontend
2. FastAPI backend creates job, saves image to `storage/images/`
3. Background task orchestrates platform-specific automation
4. Selenium opens local Chrome, navigates to marketplace sites
5. Automation logs to `storage/logs/{job_id}.log`
6. Frontend polls job status and displays real-time logs
7. Results stored in `storage/logs/jobs.json`

### Key Components
- **Backend** (`backend/app/`): FastAPI API + background job orchestration
- **Frontend** (`frontend/src/`): React UI with Tailwind styling
- **Automation** (`backend/app/automation/`): Platform-specific Selenium scripts
- **Storage** (`storage/`): Local file system for images and logs (no database)

## Critical Knowledge for AI Agents

### 1. Automation Mode Architecture

**Host Mode (Default & Recommended)**:
- Selenium runs **outside** Docker, using host machine's ChromeDriver
- Backend API runs in Docker but calls host's ChromeDriver via mounted volume
- Rationale: Users need to see browser, handle CAPTCHAs, verify actions
- Setup: `./run_local.sh` - mounts ChromeDriver path from `.env`

**Container Mode (Optional)**:
- Selenium runs in Docker with VNC for remote viewing
- Tradeoff: Requires VNC client, adds complexity, but more portable
- Setup: `./run_container_mode.sh` - sets `AUTOMATION_MODE=container`

**When modifying**: Never force headless mode in automation scripts - users must see what's happening for safety and CAPTCHA handling.

### 2. Selector Maintenance Pattern

All marketplace selectors live at the **top of automation files** in a `SELECTORS` dict:

```python
# backend/app/automation/ebay_automation.py
SELECTORS = {
    "login_email": "#login-email",  # Comment explains how to find if site changes
    "submit_button": "button[type='submit']#postad-submit",
}
```

**Why**: Marketplaces update their HTML frequently. This centralizes selector updates.

**When site breaks**: 
1. Open browser DevTools (F12)
2. Inspect failing element
3. Update selector in `SELECTORS` dict
4. Test with dry-run mode

### 3. Job State Management

Jobs are tracked in memory and persisted to `storage/logs/jobs.json`:

```python
# backend/app/automation/job_manager.py - thread-safe job tracking
class JobManager:
    def create_job(...) -> dict  # Creates job, saves to JSON
    def update_job(job_id, **kwargs)  # Updates status/results
    def update_platform_result(job_id, platform, result)  # Per-platform results
```

**No database**: Everything is file-based for simplicity. Logs in `storage/logs/{job_id}.log`.

### 4. Error Handling & Manual Intervention

Automation scripts detect CAPTCHA/MFA and pause for manual intervention:

```python
def _check_for_captcha_or_mfa(self) -> bool:
    # Looks for CAPTCHA iframe or MFA input
    # If found, logs warning and waits 300s for user to complete
```

**Critical**: Never try to bypass CAPTCHAs - this violates ethics and TOS. Always pause and let user solve.

### 5. Dry Run Mode

Controlled by `dry_run` flag (boolean):
- Navigates to pages ✅
- Fills all form fields ✅
- Stops before clicking "Submit" ✅
- Keeps browser open 10s for review ✅

```python
def submit_listing(self):
    if self.dry_run:
        self.logger.info("🔍 DRY RUN MODE: Would submit here")
        time.sleep(10)  # Review time
        return {"status": "success", "message": "Dry run - not submitted"}
```

## Development Workflows

### Adding a New Marketplace

1. Create `backend/app/automation/{platform}_automation.py` with class implementing:
   - `login_if_needed() -> dict`
   - `prepare_listing(image_path, description, price) -> dict`
   - `submit_listing() -> dict`
   - `run(image_path, description, price) -> dict`

2. Register in `backend/app/automation/orchestrator.py`:
   ```python
   automation_classes = {
       "ebay": EbayAutomation,
       "vinted": VintedAutomation,
       "newplatform": NewPlatformAutomation,  # Add here
   }
   ```

3. Update frontend `UploadForm.jsx` to add checkbox for new platform

4. Add credentials to `.env.example`

### Running Tests

```bash
# Backend API tests
cd backend && pytest tests/test_api.py -v

# Test with dry-run (safest way to test automation)
DRY_RUN=true ./run_local.sh
```

### Local Development (Without Docker)

```bash
# Backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install && npm run dev  # Runs on :5173
```

### Debugging Automation

1. Enable dry-run mode to see browser actions without submitting
2. Check logs: `tail -f storage/logs/{job_id}.log`
3. View backend logs: `docker-compose logs -f backend`
4. Selectors failing? Inspect element in browser, update `SELECTORS` dict
5. ChromeDriver version mismatch? `chromedriver --version` vs `google-chrome --version`

## Common Pitfalls & Solutions

### "SessionNotCreatedException: ChromeDriver only supports Chrome version X"
**Cause**: ChromeDriver version doesn't match Chrome version  
**Fix**: Download matching ChromeDriver from https://chromedriver.chromium.org/, update `CHROMEDRIVER_PATH` in `.env`

### "Element not found" errors in automation
**Cause**: Marketplace changed their HTML selectors  
**Fix**: Open site in browser, inspect element (F12), update `SELECTORS` dict in relevant automation file

### Frontend can't reach backend
**Cause**: CORS misconfiguration  
**Fix**: Add frontend URL to `CORS_ORIGINS` in `.env`: `CORS_ORIGINS=http://localhost:5173,http://localhost:3000`

### Docker can't find ChromeDriver (host mode)
**Cause**: ChromeDriver path not mounted correctly  
**Fix**: Check `docker-compose.yml` volume mount matches `CHROMEDRIVER_PATH` in `.env`

## Project-Specific Conventions

### Code Style
- Python: Type hints, docstrings for all public methods
- JavaScript: ESLint config in `frontend/`, functional components with hooks
- Comments: Explain **why**, not what. Especially for workarounds.

### Logging
- Use job-specific logger in automation: `self.logger.info(...)`
- Logs auto-write to `storage/logs/{job_id}.log`
- Include emojis for user-facing messages: ✅ ⚠️ ❌ 🔍

### Environment Variables
- All secrets in `.env` (never commit!)
- `.env.example` documents all required vars with examples
- Use `os.getenv()` with sensible defaults

### File Organization
```
backend/app/
├── main.py                    # API routes, FastAPI app
├── automation/
│   ├── orchestrator.py        # Multi-platform coordinator
│   ├── job_manager.py         # Job state persistence
│   ├── ebay_automation.py     # eBay-specific Selenium
│   └── vinted_automation.py   # Vinted-specific Selenium

frontend/src/
├── App.jsx                    # Main component, routing
├── components/
│   ├── UploadForm.jsx         # Listing creation UI
│   └── LogsView.jsx           # Job monitoring UI
└── ApiClient.js               # Backend API calls
```

## Security & Ethics

### Non-Negotiables
1. **No CAPTCHA bypass**: Always pause for manual intervention
2. **No credential hardcoding**: Use `.env` or OS keychain
3. **Respect TOS**: Warn users about platform anti-bot policies
4. **Rate limiting**: Don't enable bulk/automated submission without user control
5. **Transparency**: Non-headless by default so users see everything

### Recommended Patterns
- Validate `.env` permissions (should be 600)
- Log sensitive operations (login, submission) at INFO level
- Keep browser open after errors so user can inspect
- Include dry-run mode for all new platforms

## Integration Points

### Backend → Automation
- `app.main.py` creates job, adds background task
- `orchestrator.py` runs automation for each platform
- Per-platform automation classes return `{"status": "success"|"error", "message": "..."}`

### Frontend → Backend
- `ApiClient.js` wraps all API calls
- `createListing()` returns `{job_id, status, message}`
- `getJobStatus(job_id)` polls every 3s until completion

### Selenium → Chrome
- Host mode: `webdriver.Chrome(service=Service(CHROMEDRIVER_PATH))`
- Container mode: `webdriver.Remote(command_executor=f"http://{SELENIUM_HOST}:4444/wd/hub")`
- Decision based on `AUTOMATION_MODE` env var

## Key Files to Reference

When making changes, always check these first:
- **Selectors**: `backend/app/automation/*_automation.py` (top of file)
- **API routes**: `backend/app/main.py`
- **Environment config**: `.env.example`
- **Docker setup**: `docker-compose.yml`, `run_local.sh`
- **Frontend API calls**: `frontend/src/ApiClient.js`

## Testing Strategy

### Unit Tests
- `backend/tests/test_api.py`: API endpoint validation
- Mock Selenium for automation tests (no real browser needed)

### Integration Tests
- Use dry-run mode to test full flow without submitting
- Test with throwaway marketplace accounts (never use real accounts in tests!)

### Manual Testing Checklist
1. ✅ Health check responds: `curl http://localhost:8000/health`
2. ✅ Upload image with preview
3. ✅ Dry-run completes without submission
4. ✅ Live mode submits (test account only!)
5. ✅ Logs display in real-time
6. ✅ CAPTCHA handling pauses correctly

## Extending the Project

### To add a feature:
1. Backend change? Update `backend/app/main.py` or `automation/`
2. Frontend change? Update `frontend/src/components/`
3. Both? API client → Backend route → Frontend component

### To add a platform:
1. Copy `vinted_automation.py` as template
2. Update `SELECTORS` dict with new site's elements
3. Register in `orchestrator.py`
4. Add frontend checkbox
5. Test with dry-run first!

### To change automation behavior:
- **Don't modify** core Selenium setup unless necessary
- **Do modify** platform-specific logic in automation files
- **Always test** with dry-run before live mode

---

**Remember**: This tool automates web forms but respects user control and platform policies. When in doubt, prioritize transparency and safety over automation speed.