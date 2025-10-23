# Zweitehand - Marketplace Automation Platform

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![React](https://img.shields.io/badge/react-18.3-blue.svg)

**Zweitehand** (German for "second-hand") is a local web application that automates listing publication to marketplace platforms like eBay Kleinanzeigen and Vinted. Upload an image, enter a description and price, select target platforms, and let the automation handle the rest using browser automation.

⚠️ **Important**: This tool uses browser automation (Selenium) to interact with marketplaces. Always respect platform Terms of Service and use responsibly. The tool is designed for personal use and includes safety features like dry-run mode and manual intervention points.

## 🎯 Features

- **Multi-Platform Support**: Publish to eBay Kleinanzeigen and Vinted simultaneously
- **Visual Browser Automation**: Watch the browser fill forms in real-time (non-headless by default)
- **Dry Run Mode**: Preview automation without actually submitting listings
- **Two Automation Modes**:
  - **Host Mode** (Recommended): Uses your local Chrome browser and ChromeDriver
  - **Container Mode**: Runs Selenium in Docker with VNC for remote viewing
- **Job Tracking**: Monitor automation progress with real-time logs
- **Local Storage**: All images and logs stored locally, no cloud dependencies
- **CAPTCHA/MFA Handling**: Automatic pause for manual intervention when needed
- **Modern UI**: Clean React interface with Tailwind CSS

## 📋 Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Detailed Setup](#detailed-setup)
- [Usage](#usage)
- [Architecture](#architecture)
- [Troubleshooting](#troubleshooting)
- [Security](#security)
- [Extending](#extending)
- [License](#license)

## 🔧 Prerequisites

### Required

- **Python 3.11+** - Backend runtime
- **Node.js 18+** - Frontend build tools
- **Docker & Docker Compose** - Containerization
- **Google Chrome** - For browser automation (version 120+)
- **ChromeDriver** - Must match your Chrome version

### Optional

- **VNC Viewer** - For viewing containerized Selenium (container mode only)

### Platform-Specific Notes

#### macOS (Primary Development Platform)

```bash
# Install Homebrew if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python@3.11 node docker
brew install --cask docker google-chrome

# Install ChromeDriver
brew install --cask chromedriver

# Verify ChromeDriver can run (may need to allow in System Preferences)
chromedriver --version

# If you get a security warning, run:
xattr -d com.apple.quarantine $(which chromedriver)
```

#### Linux (Ubuntu/Debian)

```bash
# Install Python and Node
sudo apt update
sudo apt install python3.11 python3-pip nodejs npm

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Chrome
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt-get install -f

# Install ChromeDriver (must match Chrome version)
# Check Chrome version: google-chrome --version
wget https://chromedriver.storage.googleapis.com/LATEST_RELEASE
CHROMEDRIVER_VERSION=$(cat LATEST_RELEASE)
wget https://chromedriver.storage.googleapis.com/$CHROMEDRIVER_VERSION/chromedriver_linux64.zip
unzip chromedriver_linux64.zip
sudo mv chromedriver /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver
```

#### Windows

```powershell
# Install Chocolatey package manager
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Install dependencies
choco install python nodejs docker-desktop googlechrome

# Download ChromeDriver from https://chromedriver.chromium.org/
# Extract to C:\WebDriver\chromedriver.exe
# Add C:\WebDriver to PATH environment variable
```

## 🚀 Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/Mathias-C/zweitehand.git
cd zweitehand

# 2. Create environment configuration
cp .env.example .env
nano .env  # Fill in your marketplace credentials

# 3. Run in host mode (recommended)
./run_local.sh

# 4. Open browser
open http://localhost:3000
```

That's it! The script handles Docker build and startup automatically.

## 📖 Detailed Setup

### 1. Environment Configuration

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# eBay Kleinanzeigen
EBAY_USERNAME=your_email@example.com
EBAY_PASSWORD=your_password

# Vinted
VINTED_EMAIL=your_email@example.com
VINTED_PASSWORD=your_password

# Automation settings
AUTOMATION_MODE=host  # or "container"
CHROMEDRIVER_PATH=/usr/local/bin/chromedriver
DRY_RUN=false  # Set to true for testing

# Ports
BACKEND_PORT=8000
FRONTEND_PORT=3000
```

**🔒 Security Note**: Never commit `.env` to version control. Consider using your OS keychain:

```bash
# macOS example: Store password in keychain
security add-generic-password -a "$USER" -s "zweitehand_ebay" -w "your_password"

# Retrieve in script:
security find-generic-password -a "$USER" -s "zweitehand_ebay" -w
```

### 2. ChromeDriver Setup

ChromeDriver version **must match** your Chrome version.

```bash
# Check Chrome version
google-chrome --version  # Linux
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --version  # macOS

# Download matching ChromeDriver from:
# https://chromedriver.chromium.org/downloads

# Or use automatic installer (macOS):
brew install --cask chromedriver

# Verify installation
chromedriver --version

# Update .env with path
echo "CHROMEDRIVER_PATH=$(which chromedriver)" >> .env
```

### 3. Choose Automation Mode

#### Host Mode (Recommended)

Uses your local Chrome browser - you can see everything happening in real-time.

```bash
./run_local.sh
```

**Pros**:
- See browser in real-time on your actual screen
- Easier debugging and CAPTCHA handling
- Uses your local browser session/cookies
- Faster and more reliable

**Cons**:
- Requires ChromeDriver installation
- Chrome must be installed on host

#### Container Mode

Runs Selenium in Docker with VNC for remote viewing.

```bash
./run_container_mode.sh

# View browser at http://localhost:7900
# Default VNC password: secret
```

**Pros**:
- No local ChromeDriver needed
- Consistent environment
- Can run on headless servers with VNC

**Cons**:
- Must use VNC to view browser
- Slightly slower
- More complex setup

### 4. Manual Backend/Frontend Setup (Alternative)

If you prefer not to use Docker:

#### Backend

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # For testing

# Run server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

## 🎮 Usage

### Basic Workflow

1. **Start the application**:
   ```bash
   ./run_local.sh
   ```

2. **Open the web interface**: http://localhost:3000

3. **Create a listing**:
   - Upload product image
   - Enter description (min 10 characters)
   - Set price in EUR
   - Select platforms (eBay, Vinted, or both)
   - Toggle dry-run if testing
   - Click "Create Listing"

4. **Monitor progress**:
   - View real-time logs
   - Watch browser automation (host mode)
   - See per-platform results

5. **Review results**:
   - Check success/error status for each platform
   - View full automation logs
   - Images saved in `storage/images/`
   - Logs saved in `storage/logs/`

### Dry Run Mode

Test automation without actually submitting:

```bash
# Enable in .env
DRY_RUN=true

# Or toggle in UI before submission
```

Dry run will:
- Navigate to listing pages
- Fill out all forms
- Stop before clicking "Submit"
- Keep browser open for review

### Handling CAPTCHA/MFA

The automation automatically detects CAPTCHA and MFA challenges:

1. **Automation pauses** when detected
2. **Browser stays open** for manual intervention
3. **Log message appears**: "Manual intervention required"
4. **Complete the challenge** in the browser window
5. **Automation resumes** automatically after timeout

Timeout default: 5 minutes (300 seconds)

### API Usage

Backend API is available at `http://localhost:8000/api`:

```bash
# Health check
curl http://localhost:8000/health

# Create listing
curl -X POST http://localhost:8000/api/listings \
  -F "image=@product.jpg" \
  -F "description=Great condition laptop" \
  -F "price=350" \
  -F "platforms=ebay,vinted" \
  -F "dry_run=false"

# Get job status
curl http://localhost:8000/api/jobs/{job_id}

# List all jobs
curl http://localhost:8000/api/jobs
```

API documentation: http://localhost:8000/docs

## 🏗️ Architecture

### Project Structure

```
zweitehand/
├── backend/                  # FastAPI backend
│   ├── app/
│   │   ├── main.py          # API routes and server
│   │   ├── automation/
│   │   │   ├── ebay_automation.py    # eBay Kleinanzeigen automation
│   │   │   ├── vinted_automation.py  # Vinted automation
│   │   │   ├── orchestrator.py       # Multi-platform coordinator
│   │   │   └── job_manager.py        # Job state management
│   │   └── __init__.py
│   ├── tests/               # pytest test suite
│   │   ├── test_api.py
│   │   └── __init__.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/                # React + Vite frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── UploadForm.jsx   # Listing creation form
│   │   │   └── LogsView.jsx     # Job monitoring view
│   │   ├── ApiClient.js         # Backend API client
│   │   ├── App.jsx              # Main app component
│   │   ├── main.jsx             # Entry point
│   │   └── index.css            # Tailwind styles
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── package.json
│   ├── Dockerfile
│   └── nginx.conf
├── storage/
│   ├── images/              # Uploaded product images
│   └── logs/                # Job execution logs
├── .github/
│   └── copilot-instructions.md
├── docker-compose.yml       # Multi-service orchestration
├── .env.example             # Environment template
├── .gitignore
├── run_local.sh            # Host automation mode launcher
├── run_container_mode.sh   # Container mode launcher
├── LICENSE
└── README.md
```

### Technology Stack

#### Backend
- **FastAPI**: Modern, fast web framework
- **Selenium**: Browser automation
- **Uvicorn**: ASGI server
- **Pydantic**: Data validation

#### Frontend
- **React 18**: UI framework
- **Vite**: Build tool and dev server
- **Tailwind CSS**: Utility-first styling
- **Fetch API**: HTTP client

#### Infrastructure
- **Docker**: Containerization
- **Docker Compose**: Multi-container orchestration
- **Nginx**: Frontend serving in production
- **ChromeDriver/Selenium**: Browser automation

### Design Decisions

#### Why FastAPI?
- Fast, modern Python web framework
- Automatic OpenAPI documentation
- Native async support
- Type hints with Pydantic

#### Why Vite + React?
- Lightning-fast HMR during development
- Modern build tooling
- Smaller bundle sizes than CRA
- Better developer experience

#### Why Selenium?
- No official marketplace APIs
- Mature browser automation
- Cross-platform support
- Active community

#### Why Default to Host Automation?
- Users can see what's happening in real-time
- Easier to handle CAPTCHAs and MFA
- No VNC overhead
- Better debugging experience
- Can leverage existing browser sessions

#### Why Docker?
- Consistent environment across machines
- Easy dependency management
- Simple deployment
- Isolates application from host

## 🔧 Troubleshooting

### ChromeDriver Issues

**Error**: `SessionNotCreatedException: session not created: This version of ChromeDriver only supports Chrome version X`

**Solution**: ChromeDriver and Chrome versions must match exactly.

```bash
# Check Chrome version
google-chrome --version

# Download matching ChromeDriver
# https://chromedriver.chromium.org/downloads

# Update .env
CHROMEDRIVER_PATH=/path/to/new/chromedriver
```

**Error**: `chromedriver: cannot execute binary file`

**Solution** (macOS): Remove quarantine attribute

```bash
xattr -d com.apple.quarantine $(which chromedriver)
```

### Selector Updates

Websites change their HTML structure. If automation fails:

1. **Check error logs**: `storage/logs/{job_id}.log`
2. **Inspect the page**: Open browser DevTools (F12)
3. **Find the element**: Right-click → Inspect
4. **Update selector**: 
   - eBay: Edit `backend/app/automation/ebay_automation.py` → `SELECTORS` dict
   - Vinted: Edit `backend/app/automation/vinted_automation.py` → `SELECTORS` dict
5. **Test**: Run with dry-run mode

Example:

```python
# If login button changed from:
"login_submit": "#login-submit"

# To:
"login_submit": "button[data-testid='login-button']"

# Update in SELECTORS dict at top of file
```

### CAPTCHA/MFA Issues

**Problem**: Automation stuck at CAPTCHA

**Solutions**:
1. **Complete manually**: Browser window stays open for 5 minutes
2. **Use existing session**: Run Chrome with `--user-data-dir` to preserve cookies
3. **Reduce frequency**: Space out automation runs to avoid anti-bot detection

### Docker Issues

**Error**: `Cannot connect to the Docker daemon`

**Solution**:
```bash
# Start Docker Desktop (macOS/Windows)
open -a Docker

# Or start Docker service (Linux)
sudo systemctl start docker
```

**Error**: `port is already allocated`

**Solution**: Change ports in `.env`

```env
BACKEND_PORT=8001
FRONTEND_PORT=3001
```

### Permission Issues

**Error**: `Permission denied: storage/images`

**Solution**:
```bash
sudo chown -R $USER:$USER storage/
chmod -R 755 storage/
```

### Network Issues

**Error**: Frontend can't reach backend

**Solution**: Check CORS settings in `.env`

```env
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

## 🔒 Security

### Credential Management

**Never commit credentials to git**. Use one of these approaches:

#### Option 1: .env file (Default)

```bash
# Set restrictive permissions
chmod 600 .env

# Add to .gitignore (already done)
echo ".env" >> .gitignore
```

#### Option 2: OS Keychain (Recommended)

```bash
# macOS Keychain
security add-generic-password -a "$USER" -s "zweitehand_ebay" -w "password"

# Retrieve in code (modify automation files):
import subprocess
password = subprocess.check_output([
    'security', 'find-generic-password',
    '-a', os.getenv('USER'),
    '-s', 'zweitehand_ebay',
    '-w'
]).decode().strip()
```

#### Option 3: Environment Variables

```bash
# Set in shell profile (~/.zshrc, ~/.bashrc)
export EBAY_USERNAME="your_email@example.com"
export EBAY_PASSWORD="your_password"

# Or pass when running:
EBAY_USERNAME=user@example.com EBAY_PASSWORD=pass ./run_local.sh
```

### Ethical & Legal Considerations

⚠️ **Important Disclaimers**:

1. **Terms of Service**: Automated access may violate marketplace TOS. Use at your own risk.
2. **Anti-Bot Policies**: Marketplaces actively combat automation. Your account may be suspended.
3. **Rate Limiting**: Don't abuse the system. Space out listings reasonably.
4. **CAPTCHA**: Manual intervention is required - this tool doesn't break CAPTCHAs.
5. **Liability**: You are responsible for how you use this tool. The authors assume no liability.
6. **Personal Use**: This tool is for personal, small-scale use. Not for commercial automation.

### Recommendations

- ✅ **Do**: Use dry-run mode first
- ✅ **Do**: Space out automation runs
- ✅ **Do**: Monitor logs for issues
- ✅ **Do**: Keep credentials secure
- ❌ **Don't**: Run hundreds of listings automatically
- ❌ **Don't**: Share your credentials
- ❌ **Don't**: Bypass CAPTCHA systems
- ❌ **Don't**: Use for commercial automation

## 🧪 Testing

### Run Backend Tests

```bash
cd backend

# Install test dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test
pytest tests/test_api.py::test_health_check -v
```

### Manual Test Checklist

- [ ] Backend health check responds
- [ ] Frontend loads without errors
- [ ] Image upload works with preview
- [ ] Form validation catches errors
- [ ] Dry-run mode navigates but doesn't submit
- [ ] Live mode submits successfully (test account!)
- [ ] Logs display in real-time
- [ ] Job status updates correctly
- [ ] CAPTCHA handling pauses automation
- [ ] Multiple platforms work simultaneously

## 🔌 Extending to Other Marketplaces

Want to add support for another marketplace? Follow this pattern:

### 1. Create Automation Module

```bash
cd backend/app/automation
touch facebook_marketplace_automation.py
```

### 2. Implement Automation Class

```python
# facebook_marketplace_automation.py
from selenium import webdriver
from selenium.webdriver.common.by import By
# ... other imports

# Update selectors by inspecting the target site
SELECTORS = {
    "login_email": "#email",
    "login_password": "#pass",
    # ... more selectors
}

class FacebookMarketplaceAutomation:
    def __init__(self, logger, dry_run=False):
        self.logger = logger
        self.dry_run = dry_run
        # ... initialization
    
    def login_if_needed(self) -> dict:
        # Login logic
        pass
    
    def prepare_listing(self, image_path, description, price) -> dict:
        # Form filling logic
        pass
    
    def submit_listing(self) -> dict:
        # Submission logic
        pass
    
    def run(self, image_path, description, price) -> dict:
        # Orchestrate all steps
        pass
```

### 3. Register in Orchestrator

```python
# orchestrator.py
from app.automation.facebook_marketplace_automation import FacebookMarketplaceAutomation

automation_classes = {
    "ebay": EbayAutomation,
    "vinted": VintedAutomation,
    "facebook": FacebookMarketplaceAutomation,  # Add new platform
}
```

### 4. Update Frontend

```jsx
// UploadForm.jsx
const [platforms, setPlatforms] = useState({
  ebay: true,
  vinted: true,
  facebook: false,  // Add new platform
});

// Add checkbox in JSX:
<label className="flex items-center">
  <input
    type="checkbox"
    checked={platforms.facebook}
    onChange={() => handlePlatformToggle('facebook')}
  />
  <span className="ml-2">Facebook Marketplace</span>
</label>
```

### 5. Add Credentials to .env

```env
# .env.example
FACEBOOK_EMAIL=your_email@example.com
FACEBOOK_PASSWORD=your_password
```

### 6. Test Thoroughly

```bash
# Test with dry-run first
DRY_RUN=true ./run_local.sh

# Then test live (with test account!)
```

## 📊 Monitoring & Logs

### Log Locations

- **Job logs**: `storage/logs/{job_id}.log`
- **Jobs state**: `storage/logs/jobs.json`
- **Docker logs**: `docker-compose logs -f backend`

### Log Format

```
2025-10-22 10:30:15 - INFO - Starting automation job abc-123
2025-10-22 10:30:16 - INFO - Platforms: ebay, vinted
2025-10-22 10:30:16 - INFO - Dry run: False
2025-10-22 10:30:18 - INFO - Chrome WebDriver initialized
2025-10-22 10:30:20 - INFO - Checking login status...
```

### View Logs in Real-Time

```bash
# Backend logs
docker-compose logs -f backend

# All logs
docker-compose logs -f

# Specific job log
tail -f storage/logs/{job_id}.log
```

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Backend development with hot reload
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload

# Frontend development with HMR
cd frontend
npm install
npm run dev

# Run tests before PR
cd backend && pytest
cd frontend && npm run lint
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- UI powered by [React](https://react.dev/) and [Tailwind CSS](https://tailwindcss.com/)
- Browser automation via [Selenium](https://www.selenium.dev/)
- Inspired by the need for ethical, transparent automation tools

## 📧 Support

- **Issues**: [GitHub Issues](https://github.com/Mathias-C/zweitehand/issues)
- **Discussions**: [GitHub Discussions](https://github.com/Mathias-C/zweitehand/discussions)

---

**Disclaimer**: This tool is provided as-is for educational and personal use. Always respect website Terms of Service and use automation responsibly. The authors are not responsible for any misuse or account suspensions resulting from use of this tool.