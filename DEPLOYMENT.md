# Juspaid RAG Bot — Deployment Guide (Windows Amazon EC2)

Step-by-step guide for deploying this project on a **Windows Amazon EC2 VPS**, running **Telegram**, optional **WhatsApp**, and the document ingestion pipeline.

All commands, file paths, and scripts below refer to **this repository** (`tgbot/`).

---

## Table of Contents

1. [Quick Answers](#1-quick-answers)
2. [Project Files You Will Run](#2-project-files-you-will-run)
3. [Architecture](#3-architecture)
4. [Server Sizing (Windows EC2)](#4-server-sizing-windows-ec2)
5. [Ingestion & Website Scraping](#5-ingestion--website-scraping)
6. [Environment Variables](#6-environment-variables)
7. [Windows EC2 Deployment — Step by Step (Recommended)](#7-windows-ec2-deployment--step-by-step-recommended)
8. [Run as Windows Services (Auto-Start on Boot)](#8-run-as-windows-services-auto-start-on-boot)
9. [Optional: Docker on Windows](#9-optional-docker-on-windows)
10. [WhatsApp Setup (Complete Guide)](#10-whatsapp-setup-complete-guide)
11. [HTTPS for WhatsApp Webhook (Windows)](#11-https-for-whatsapp-webhook-windows)
12. [Day-to-Day Operations](#12-day-to-day-operations)
13. [Troubleshooting](#13-troubleshooting)

---

## 1. Quick Answers

### Is `ingest.py` in this project?

**Yes.** It lives in the project root:

```
tgbot/
├── ingest.py          ← document + website ingestion
├── main.py            ← Telegram bot
├── whatsapp_main.py   ← WhatsApp bot
├── scheduler.py       ← auto website refresh (every 48h)
└── ...
```

### Do I need to run `ingest.py`?

**Yes — at least once** before the bot can answer from your documents.

| When | Run ingest? |
|------|-------------|
| First deployment | **Yes** — required |
| Added/changed PDFs in `docs/` | **Yes** |
| Want to refresh website data manually | **Yes** |
| Only chatting (no doc changes) | No |
| Website changed | Scheduler handles it automatically (if `scheduler.py` is running) |

On Windows, from the project folder:

```powershell
cd C:\Apps\tgbot
uv run ingest.py
```

PDF images are **skipped by default** (faster, cheaper). To include them:

```powershell
uv run ingest.py --with-images
```

### If I run `ingest.py` again, does it delete old web-scraped data?

**Yes — old scraped data is fully replaced.** This is implemented in `src/services/ingestion_service.py`:

| What | What happens on re-run |
|------|------------------------|
| `data/chroma_db/` | **Deleted and rebuilt** (`reset_vector_store()`) — no duplicate chunks |
| `data/scraped_websites/` | **Folder wiped and rewritten** with fresh markdown (`save_scraped_websites()`) |
| `data/key_facts.json` | **Overwritten** with newly extracted facts |
| `data/site_hash.txt` | Updated by scheduler when website changes |

You do **not** need to manually delete old scrape files before re-running ingest.

### How do I run Telegram?

```powershell
cd C:\Apps\tgbot
uv run main.py
```

The bot uses **polling** (it calls Telegram's servers). No inbound port needs to be opened for Telegram.

Test in Telegram: open your bot → send `/start`.

---

## 2. Project Files You Will Run

| File | Purpose | Command |
|------|---------|---------|
| `ingest.py` | Load PDFs + scrape website → ChromaDB | `uv run ingest.py` |
| `main.py` | Telegram bot | `uv run main.py` |
| `whatsapp_main.py` | WhatsApp webhook server (port 5000) | `uv run whatsapp_main.py` |
| `scheduler.py` | Check website every 48h, re-ingest if changed | `uv run scheduler.py` |

---

## 3. Architecture

```
Telegram user  →  main.py  ──┐
                              ├──→  RAG (OpenAI + ChromaDB in data/)
WhatsApp user  →  whatsapp_main.py :5000 ──┘

ingest.py  →  docs/*.pdf  +  juspaidinternational.com  →  data/chroma_db/
scheduler.py  →  monitors website  →  re-runs ingest if site changed
```

| Service | Needs public URL? | Port |
|---------|-------------------|------|
| Telegram | No | — |
| WhatsApp | **Yes (HTTPS)** | 5000 (internal; expose via Cloudflare Tunnel) |
| Scheduler | No | — |
| Ingest | No | — |

---

## 4. Server Sizing (Windows EC2)

Based on measured data from this project's current corpus.

### 4.1 Data on disk (current project)

| Item | Size |
|------|------|
| PDFs in `docs/` | ~10.5 MB (2 files) |
| ChromaDB `data/chroma_db/` | ~10 MB |
| Vector chunks (with images) | ~671 chunks |
| Vector chunks (without `--with-images`) | ~482 chunks (estimated) |
| Website chunks | ~323 chunks (~51% of stored text) |

### 4.2 RAM (Windows Server)

| Component | RAM |
|-----------|-----|
| Windows Server 2022 (idle) | ~1.5–2 GB |
| Telegram bot | ~150–350 MB |
| WhatsApp bot | ~150–300 MB |
| Scheduler | ~100–200 MB (spikes to ~1 GB during website crawl) |
| Ingest (running) | ~1–2 GB peak |
| **Recommended instance** | **`t3.large` — 8 GB RAM** |
| Minimum (TG only, tight) | `t3.medium` — 4 GB RAM |

### 4.3 Disk

| Item | Size |
|------|------|
| Windows Server | ~25–30 GB |
| Python + dependencies (`.venv`) | ~1–2 GB |
| App + data + logs | ~1–5 GB |
| **Recommended EBS volume** | **50 GB gp3 SSD** |

### 4.4 Recommended EC2 settings

| Setting | Value |
|---------|-------|
| AMI | **Microsoft Windows Server 2022 Base** |
| Instance type | **t3.large** (2 vCPU, 8 GB RAM) |
| Storage | 50 GB gp3 |
| Security group inbound | RDP **3389** (your IP only) |

---

## 5. Ingestion & Website Scraping

### What `ingest.py` does (in order)

1. Loads PDF/TXT text from `docs/`
2. Skips PDF images by default (use `--with-images` to enable GPT-4 Vision)
3. Deep-crawls `https://www.juspaidinternational.com/` (up to 30 pages) via crawl4ai
4. Chunks text (1000 chars, 200 overlap)
5. **Deletes** old `data/chroma_db/` and builds a fresh vector index
6. Saves website markdown to `data/scraped_websites/` (replaces previous files)
7. Writes `data/key_facts.json` (website facts override PDF when they conflict)

### First-time ingest on Windows

Requires **Playwright Chromium** (for website crawl):

```powershell
cd C:\Apps\tgbot
uv sync
uv run playwright install chromium
uv run ingest.py
```

Ingest takes roughly **5–20 minutes** depending on network and PDF count.

---

## 6. Environment Variables

### Step 1: Create `.env`

```powershell
cd C:\Apps\tgbot
copy .env.example .env
notepad .env
```

### Step 2: Fill in required values

```ini
TELEGRAM_BOT_TOKEN=your_token_from_botfather
OPENAI_API_KEY=your_openai_key
```

Get Telegram token: message [@BotFather](https://t.me/botfather) → `/newbot` → copy token.

Get OpenAI key: [platform.openai.com/api-keys](https://platform.openai.com/api-keys)

### WhatsApp (only if using WhatsApp)

```ini
WHATSAPP_BUSINESS_ACCOUNT_ID=...
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_ACCESS_TOKEN=...
WHATSAPP_VERIFY_TOKEN=your_own_secret_string
```

See [Section 10](#10-whatsapp-setup-complete-guide) for how to obtain each value.

> **Note:** `TELEGRAM_BOT_TOKEN` is required by the app config even if you only run WhatsApp.

---

## 7. Windows EC2 Deployment — Step by Step (Recommended)

This method runs Python directly on Windows (no Docker). It is the most reliable approach on Windows Server.

### Step 1: Launch the EC2 instance

1. Sign in to [AWS Console](https://console.aws.amazon.com/ec2)
2. Click **EC2** → **Launch instance**
3. Set:
   - **Name:** `juspaid-tgbot`
   - **AMI:** Microsoft Windows Server 2022 Base
   - **Instance type:** `t3.large`
   - **Key pair:** Create new → download `.pem` file
   - **Network settings:** Create security group
     - Allow **RDP (3389)** from **My IP**
     - Do **not** open port 5000 publicly (use Cloudflare Tunnel for WhatsApp later)
   - **Storage:** 50 GB gp3
4. Click **Launch instance**
5. Wait until **Instance state** = **Running**

### Step 2: Get the Administrator password

1. Select your instance → **Connect**
2. Tab **RDP client** → **Get password**
3. Upload your `.pem` key file → **Decrypt password**
4. Copy the **Password** shown

### Step 3: Connect via Remote Desktop

1. On the same **RDP client** tab, download the **Remote Desktop file**
2. Open it on your PC (Windows: built-in Remote Desktop Connection)
3. Log in:
   - **User:** `Administrator`
   - **Password:** decrypted password from Step 2

You are now on the Windows VPS desktop.

### Step 4: Install Git and FFmpeg

Open **PowerShell as Administrator** (right-click Start → Windows PowerShell (Admin)):

```powershell
# Allow script installs
Set-ExecutionPolicy Bypass -Scope Process -Force

# Install Chocolatey (Windows package manager)
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
```

Close PowerShell, open a **new** Administrator PowerShell:

```powershell
choco install git ffmpeg -y
refreshenv
git --version
ffmpeg -version
```

Both commands should print version numbers.

### Step 5: Install uv (Python package manager)

In PowerShell (Administrator or normal):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close and reopen PowerShell, then verify:

```powershell
uv --version
```

`uv` automatically installs Python 3.10+ when you run `uv sync` in the project.

### Step 6: Clone the project

```powershell
mkdir C:\Apps
cd C:\Apps
git clone <your-repo-url> tgbot
cd C:\Apps\tgbot
```

Replace `<your-repo-url>` with the actual Git URL.

### Step 7: Configure `.env`

```powershell
copy .env.example .env
notepad .env
```

Paste your real tokens. Save and close Notepad.

### Step 8: Install Python dependencies

```powershell
cd C:\Apps\tgbot
uv sync
```

This creates `.venv\` in the project folder and installs all packages from `pyproject.toml`.

### Step 9: Install Playwright browser (required for website scrape)

```powershell
uv run playwright install chromium
```

### Step 10: Add PDF documents

Copy your PDF files into `C:\Apps\tgbot\docs\`:

- Via RDP: copy/paste files into `C:\Apps\tgbot\docs\` in File Explorer
- Or from your PC: drag-and-drop through the RDP session

Expected files (example from this repo):

- `BROCHURE CAVE.pdf`
- `Sandalwood Cave Forest Report.pdf`

### Step 11: Run ingestion (first time)

```powershell
cd C:\Apps\tgbot
uv run ingest.py
```

Wait until you see **Ingestion completed successfully!**

Verify data was created:

```powershell
dir data\chroma_db
dir data\scraped_websites
type data\key_facts.json
```

### Step 12: Test Telegram bot (manual)

```powershell
cd C:\Apps\tgbot
uv run main.py
```

You should see:

```
TELEGRAM RAG BOT
Vector store: ...
Starting bot...
```

Open Telegram on your phone → find your bot → send `/start`. You should get a welcome reply.

Press **Ctrl+C** in PowerShell to stop the bot after testing.

### Step 13: (Optional) Test WhatsApp bot

Only if WhatsApp credentials are in `.env`:

```powershell
uv run whatsapp_main.py
```

Webhook must be configured separately (Sections 10–11). Telegram does **not** need this step.

### Step 14: Set up auto-start (next section)

Use NSSM Windows services so bots survive reboots.

---

## 8. Run as Windows Services (Auto-Start on Boot)

Use **NSSM** (Non-Sucking Service Manager) to run the bots as Windows services.

### Step 1: Install NSSM

PowerShell as Administrator:

```powershell
choco install nssm -y
```

### Step 2: Create logs folder

```powershell
mkdir C:\Apps\tgbot\logs
```

### Step 3: Install Telegram service

```powershell
nssm install JuspaidTelegramBot "C:\Apps\tgbot\.venv\Scripts\python.exe" "C:\Apps\tgbot\main.py"
nssm set JuspaidTelegramBot AppDirectory "C:\Apps\tgbot"
nssm set JuspaidTelegramBot DisplayName "Juspaid Telegram RAG Bot"
nssm set JuspaidTelegramBot Description "Telegram chatbot for Juspaid Real Estate"
nssm set JuspaidTelegramBot Start SERVICE_AUTO_START
nssm set JuspaidTelegramBot AppStdout "C:\Apps\tgbot\logs\telegram_stdout.log"
nssm set JuspaidTelegramBot AppStderr "C:\Apps\tgbot\logs\telegram_stderr.log"
```

The service reads `.env` automatically because `main.py` loads it via `src/core/config.py`.

### Step 4: Install WhatsApp service (optional)

```powershell
nssm install JuspaidWhatsAppBot "C:\Apps\tgbot\.venv\Scripts\python.exe" "C:\Apps\tgbot\whatsapp_main.py"
nssm set JuspaidWhatsAppBot AppDirectory "C:\Apps\tgbot"
nssm set JuspaidWhatsAppBot DisplayName "Juspaid WhatsApp RAG Bot"
nssm set JuspaidWhatsAppBot Start SERVICE_AUTO_START
nssm set JuspaidWhatsAppBot AppStdout "C:\Apps\tgbot\logs\whatsapp_stdout.log"
nssm set JuspaidWhatsAppBot AppStderr "C:\Apps\tgbot\logs\whatsapp_stderr.log"
```

### Step 5: Install Scheduler service (recommended)

```powershell
nssm install JuspaidScheduler "C:\Apps\tgbot\.venv\Scripts\python.exe" "C:\Apps\tgbot\scheduler.py"
nssm set JuspaidScheduler AppDirectory "C:\Apps\tgbot"
nssm set JuspaidScheduler DisplayName "Juspaid Website Update Scheduler"
nssm set JuspaidScheduler Start SERVICE_AUTO_START
nssm set JuspaidScheduler AppStdout "C:\Apps\tgbot\logs\scheduler_stdout.log"
nssm set JuspaidScheduler AppStderr "C:\Apps\tgbot\logs\scheduler_stderr.log"
```

### Step 6: Start services

```powershell
nssm start JuspaidTelegramBot
nssm start JuspaidWhatsAppBot
nssm start JuspaidScheduler
```

Check status:

```powershell
nssm status JuspaidTelegramBot
Get-Service Juspaid*
```

View live logs:

```powershell
Get-Content C:\Apps\tgbot\logs\telegram_stdout.log -Wait
```

### Managing services later

```powershell
nssm stop JuspaidTelegramBot
nssm restart JuspaidTelegramBot
nssm edit JuspaidTelegramBot
nssm remove JuspaidTelegramBot confirm
```

---

## 9. Optional: Docker on Windows

> **Note:** Docker on Windows Server requires Docker Desktop or similar and uses more RAM than the native method above. Only use this if your team already runs Docker on the VPS.

The project's `Dockerfile` is a **Linux** image. On Windows it runs inside Docker Desktop's Linux VM — not as a native Windows container.

### Prerequisites

1. Install [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/) on the EC2 instance
2. Ensure WSL 2 or Hyper-V is enabled (Docker installer will prompt)

### Deploy with Docker Compose

```powershell
cd C:\Apps\tgbot
copy .env.example .env
notepad .env

docker compose build
docker compose run --rm ingest
docker compose up -d telegram-bot whatsapp-bot scheduler
```

Check logs:

```powershell
docker compose logs -f telegram-bot
docker compose ps
```

Re-ingest after document changes:

```powershell
docker compose run --rm ingest
```

Stop everything:

```powershell
docker compose down
```

---

## 10. WhatsApp Setup (Complete Guide)

WhatsApp uses Meta's **Cloud API**. Your server receives messages at `POST /webhook` and sends replies via the Graph API.

### 10.1 Create a Meta Developer app

1. Go to [developers.facebook.com](https://developers.facebook.com/)
2. **My Apps** → **Create App**
3. Use case: **Other** → Next → type: **Business**
4. App name: e.g. `Juspaid Property Bot` → **Create App**
5. Dashboard → **Add product** → **WhatsApp** → **Set up**

### 10.2 Get tokens and IDs

Go to **WhatsApp → API Setup**:

| `.env` variable | Where on screen |
|-----------------|-----------------|
| `WHATSAPP_PHONE_NUMBER_ID` | **Phone number ID** (numeric, e.g. `123456789012345`) |
| `WHATSAPP_BUSINESS_ACCOUNT_ID` | **WhatsApp Business Account ID** |
| `WHATSAPP_ACCESS_TOKEN` | **Temporary access token** (valid ~24 hours) |

Paste all three into `C:\Apps\tgbot\.env`.

### 10.3 Create `WHATSAPP_VERIFY_TOKEN`

This is a password **you invent** — Meta does not generate it:

```ini
WHATSAPP_VERIFY_TOKEN=juspaid_verify_secret_2024
```

Use the **exact same string** when configuring the webhook in Meta.

### 10.4 Permanent access token (production)

The temporary token expires. For production:

1. [business.facebook.com](https://business.facebook.com) → **Business settings**
2. **Users → System users** → **Add** → role: Admin
3. **Add assets** → select your WhatsApp Business Account → full control
4. **Generate new token** → select your app
5. Check permissions:
   - `whatsapp_business_management`
   - `whatsapp_business_messaging`
6. Copy token → `WHATSAPP_ACCESS_TOKEN` in `.env`

### 10.5 Connect your own phone number

**Test number (quick start):** Meta provides a test number on the API Setup page. Add your personal WhatsApp as a test recipient there.

**Production number:**

1. **WhatsApp → API Setup → Add phone number**
2. Use a number **not** registered on regular WhatsApp
3. Verify via SMS or voice
4. Submit **display name** for review (shows to customers)
5. Update `WHATSAPP_PHONE_NUMBER_ID` in `.env` with the new number's ID

**Migrate existing WhatsApp Business number:**

- Number must be on WhatsApp Business App
- Business Manager → WhatsApp Accounts → migrate to Cloud API
- The mobile app will stop working on that number — API takes over

### 10.6 Configure webhook in Meta

1. Ensure WhatsApp bot is running: `uv run whatsapp_main.py` or NSSM service started
2. Ensure HTTPS URL is reachable (Section 11)
3. Meta Developer Console → **WhatsApp → Configuration**
4. Webhook → **Edit**:
   - **Callback URL:** `https://bot.yourdomain.com/webhook`
   - **Verify token:** same as `WHATSAPP_VERIFY_TOKEN` in `.env`
5. Click **Verify and save** (fails if bot is not running or token mismatches)
6. **Manage** webhook fields → enable **`messages`**

### 10.7 App webhook endpoints

| Method | URL | Purpose |
|--------|-----|---------|
| GET | `/webhook` | Meta verification |
| POST | `/webhook` | Incoming messages |
| GET | `/health` | Health check |

### 10.8 Sending messages

The bot replies automatically when users message you.

**Manual test (PowerShell):**

```powershell
$token = "YOUR_ACCESS_TOKEN"
$phoneId = "YOUR_PHONE_NUMBER_ID"
$body = @{
  messaging_product = "whatsapp"
  to = "919876543210"
  type = "text"
  text = @{ body = "Hello from Juspaid!" }
} | ConvertTo-Json

Invoke-RestMethod -Uri "https://graph.facebook.com/v18.0/$phoneId/messages" `
  -Method Post `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body $body
```

`to` = country code + number, no `+` (India example: `919876543210`).

**24-hour rule:** Free-form replies only within 24 hours of the user's last message. Outside that window, use approved **message templates**.

### 10.9 Message templates (outbound / marketing)

1. Developer Console → **WhatsApp → Message templates** → **Create**
2. Name: e.g. `hello_juspaid` → submit for approval
3. Send via API with `"type": "template"`

### 10.10 Managing WhatsApp day-to-day

| Task | Where |
|------|-------|
| Analytics | Business Manager → WhatsApp Manager |
| Phone numbers | WhatsApp Manager → Phone numbers |
| Templates | Developer Console → WhatsApp → Message templates |
| Rotate token | Business Settings → System Users |
| Quality / limits | WhatsApp Manager → overview |

---

## 11. HTTPS for WhatsApp Webhook (Windows)

Meta requires **HTTPS**. Recommended on Windows: **Cloudflare Tunnel** (free SSL, no open inbound ports).

### Cloudflare Tunnel on Windows EC2

1. Create account at [Cloudflare](https://dash.cloudflare.com/)
2. Add your domain to Cloudflare
3. Go to **Zero Trust** → **Networks** → **Tunnels** → **Create a tunnel**
4. Name: `juspaid-whatsapp`
5. Environment: **Windows** — copy the install command shown
6. Run that command in PowerShell on the EC2 instance (as Administrator)
7. **Public Hostname** tab:
   - Subdomain: `bot` → `bot.yourdomain.com`
   - Service: **HTTP** → `localhost:5000`
8. Save

Your webhook URL: `https://bot.yourdomain.com/webhook`

Enter this in Meta Developer Console (Section 10.6).

### Alternative: ngrok (testing only)

```powershell
# Install ngrok from https://ngrok.com, then:
ngrok http 5000
```

Use the `https://xxxx.ngrok-free.app/webhook` URL in Meta. ngrok URLs change on restart — not for production.

---

## 12. Day-to-Day Operations

### Deployment checklist

- [ ] Windows EC2 `t3.large` running
- [ ] `.env` filled with Telegram + OpenAI keys
- [ ] PDFs in `C:\Apps\tgbot\docs\`
- [ ] `uv run ingest.py` completed successfully
- [ ] Telegram responds to `/start`
- [ ] NSSM services installed and running
- [ ] (If WhatsApp) Cloudflare Tunnel + Meta webhook verified

### Re-run ingestion

```powershell
cd C:\Apps\tgbot
uv run ingest.py
```

Old web scrape and ChromaDB data are **automatically replaced** — no manual cleanup needed.

### After adding new PDFs

1. Copy new files to `docs\`
2. Run `uv run ingest.py`
3. Bots do **not** need restart (they reload ChromaDB per query)

### Force website re-scrape

```powershell
del C:\Apps\tgbot\data\site_hash.txt
uv run python -m src.services.site_monitor
```

Or restart the scheduler service:

```powershell
nssm restart JuspaidScheduler
```

### View conversation logs

```powershell
cd C:\Apps\tgbot
uv run view_conversations.py
```

### Backup

Copy these folders/files:

```
C:\Apps\tgbot\.env
C:\Apps\tgbot\docs\
C:\Apps\tgbot\data\
C:\Apps\tgbot\conversations\
```

---

## 13. Troubleshooting

| Problem | Solution |
|---------|----------|
| `ingest.py` not found | Run from `C:\Apps\tgbot` — file is in project root |
| `Vector store not found` | Run `uv run ingest.py` first |
| Website crawl fails | Run `uv run playwright install chromium` |
| Voice messages fail | Install FFmpeg: `choco install ffmpeg -y` |
| Telegram bot silent | Check `TELEGRAM_BOT_TOKEN` in `.env`; check `logs\telegram_stderr.log` |
| WhatsApp webhook verify fails | Bot must be running; verify token must match `.env` exactly |
| WhatsApp stops after 24h | Replace temporary token with permanent System User token |
| Duplicate old website answers | Re-run `uv run ingest.py` — ChromaDB is fully rebuilt each time |
| High RAM during ingest | Stop other services temporarily; use default (no `--with-images`) |
| `uv` not recognized | Reopen PowerShell after install; or use full path to `uv.exe` |

---

## Quick Command Reference (Windows)

```powershell
cd C:\Apps\tgbot

# One-time setup
uv sync
uv run playwright install chromium
copy .env.example .env
notepad .env

# Ingest (run after setup and when docs change)
uv run ingest.py

# Run manually
uv run main.py              # Telegram
uv run whatsapp_main.py     # WhatsApp (port 5000)
uv run scheduler.py         # Website auto-update

# Service management
nssm start JuspaidTelegramBot
nssm status JuspaidTelegramBot
Get-Content logs\telegram_stdout.log -Wait
```

---

*Juspaid Real Estate — Sandalwood Cave Forest RAG Bot*
