# 🤖 Juspaid Real Estate RAG Bot

A production-ready **Telegram & WhatsApp chatbot** for Juspaid Real Estate that provides intelligent, document-based answers about the *Sandalwood Cave Forest* project using Retrieval-Augmented Generation (RAG).

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📄 **Document-based Q&A** | Answers questions from PDF/TXT documents |
| 🎤 **Voice Message Support** | Transcribes English, Malayalam, and Manglish |
| 🖼️ **Image Understanding** | GPT-4 Vision extracts info from PDF images |
| 🧠 **Conversation Memory** | Remembers context across messages |
| 🔍 **Semantic Search** | ChromaDB vector database for smart retrieval |
| 💬 **Multi-language** | English + Malayalam support |
| 📱 **Multi-platform** | Telegram + WhatsApp integration |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      USER INTERFACES                        │
├─────────────────────────┬───────────────────────────────────┤
│     Telegram Bot        │        WhatsApp Bot               │
│   (Polling Mode)        │    (FastAPI Webhook)              │
└───────────┬─────────────┴───────────────┬───────────────────┘
            │                             │
            └──────────┬──────────────────┘
                       ▼
            ┌─────────────────────┐
            │     RAG Engine      │
            │   (LangChain)       │
            └──────────┬──────────┘
                       │
         ┌─────────────┼─────────────┐
         ▼             ▼             ▼
┌──────────────┐ ┌──────────┐ ┌──────────────┐
│   ChromaDB   │ │  OpenAI  │ │   Memory     │
│ Vector Store │ │   API    │ │  (JSON)      │
└──────────────┘ └──────────┘ └──────────────┘
```

---

## 📂 Project Structure

```
tgbot/
├── docs/                    # 📚 Document storage (PDFs, TXTs)
├── data/                    # 💾 ChromaDB vector database
├── conversations/           # 💬 User conversation history
├── temp_audio/              # 🎵 Temporary audio files
├── src/
│   ├── config.py           # ⚙️ Configuration & env variables
│   ├── bot.py              # 🤖 Telegram bot handlers
│   ├── whatsapp_bot.py     # 📱 WhatsApp bot handlers
│   ├── rag_engine.py       # 🧠 RAG query logic
│   ├── ingestion.py        # 📥 Document loading & embedding
│   ├── image_processor.py  # 🖼️ GPT-4 Vision processing
│   ├── audio_processor.py  # 🎤 Voice transcription
│   └── memory.py           # 💾 Conversation memory
├── main.py                 # ▶️ Telegram bot entry point
├── whatsapp_main.py        # ▶️ WhatsApp bot entry point
├── ingest.py               # 📥 Document ingestion script
├── requirements.txt        # 📦 Python dependencies
├── .env.example            # 🔐 Environment template
└── README.md               # 📖 This file
```

---

## ⚡ Quick Start (Local Development)

### 1. Clone & Setup Environment

```bash
# Clone the repository
git clone <your-repo-url>
cd tgbot

# Install dependencies and create isolated environment automatically
uv sync
```

### 3. Install FFmpeg (Required for Audio)

**Windows:**
```bash
# Using Chocolatey
choco install ffmpeg

# Or download from: https://ffmpeg.org/download.html
```

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install -y ffmpeg
```

**MacOS:**
```bash
brew install ffmpeg
```

### 4. Configure Environment Variables

```bash
# Copy template
cp .env.example .env

# Edit .env with your values:
# TELEGRAM_BOT_TOKEN=your_token_from_botfather
# OPENAI_API_KEY=your_openai_api_key
```

### 5. Add Documents & Run Ingestion

```bash
# Place PDFs/TXTs in the docs/ folder
# Then run ingestion
uv run ingest.py
```

### 6. Start the Bot

```bash
# Telegram Bot
uv run main.py

# WhatsApp Bot (requires webhook URL)
uv run whatsapp_main.py
```

---

## 🌐 Windows VPS Deployment Guide

This section provides comprehensive deployment instructions for running the Juspaid TG Bot on a Windows Server VPS (such as AWS EC2, Azure VM, or any Windows VPS provider).

---

### 📋 Hardware Requirements

#### Quick Reference Table

| Resource | Minimum | Recommended | Heavy Usage |
|----------|---------|-------------|-------------|
| **Instance Type** | t2.small | t2.medium | t2.large |
| **vCPU** | 1 | 2 | 4 |
| **RAM** | 4 GB | 8 GB | 16 GB |
| **Storage** | 30 GB SSD | 50 GB SSD | 100 GB SSD |
| **OS** | Windows Server 2019 | Windows Server 2022 | Windows Server 2022 |

---

#### 💾 RAM Requirements (Detailed Breakdown)

| Component | Memory Usage | Notes |
|-----------|--------------|-------|
| **Windows Server OS** | ~1.5-2 GB | Base Windows Server overhead |
| **Python Runtime** | ~100-200 MB | Python interpreter and loaded modules |
| **ChromaDB Vector Store** | ~500 MB - 2 GB | Depends on document count; loads embeddings into memory |
| **OpenAI API Calls** | ~50-100 MB | HTTP client and response buffering |
| **Telegram Bot** | ~50-100 MB | python-telegram-bot library |
| **FastAPI (WhatsApp)** | ~100-200 MB | Only if running WhatsApp bot |
| **Safety Buffer** | ~1-2 GB | For spikes, updates, and stability |
| **TOTAL** | **4-8 GB** | Recommended: 8 GB for production |

> ⚠️ **Why Windows needs more RAM**: Windows Server has higher base memory usage (~1.5-2 GB) compared to Linux (~300-500 MB). This is why we recommend t2.medium (4 GB) as the minimum for Windows deployments.

---

#### 🖥️ CPU Requirements

| Workload | vCPU Needed | Explanation |
|----------|-------------|-------------|
| **Light** (<50 msgs/day) | 1 vCPU | Sufficient for small user base |
| **Medium** (50-500 msgs/day) | 2 vCPU | Handles concurrent requests better |
| **Heavy** (500+ msgs/day) | 4 vCPU | Required for high-volume production |

**CPU-intensive operations in this bot:**
- **Document ingestion** (one-time): Embedding generation is CPU-intensive
- **Voice transcription**: Processing audio files before sending to Whisper API
- **Vector similarity search**: ChromaDB performs local computations

---

#### 💿 Storage Requirements

| Component | Size | Purpose |
|-----------|------|---------|
| **Windows Server OS** | ~15-20 GB | Base Windows installation |
| **Python + Dependencies** | ~2-3 GB | Virtual environment with all packages |
| **ChromaDB Database** | ~1-5 GB | Vector embeddings (grows with documents) |
| **Source Documents** | ~1-10 GB | Your PDFs/TXT files in `/docs` folder |
| **Logs & Temp Files** | ~1-2 GB | Application logs, temp audio files |
| **Safety Buffer** | ~5-10 GB | For updates and unexpected growth |
| **TOTAL** | **30-50 GB** | Minimum 30 GB, Recommended 50 GB |

> 💡 **Tip**: Use **SSD storage (gp3)** for faster document ingestion and vector search. The performance difference is significant compared to HDD.

---

### � Software Requirements

| Software | Version | Purpose | Installation |
|----------|---------|---------|--------------|
| **Python** | 3.10+ | Main runtime for the bot | `choco install python310` |
| **FFmpeg** | Latest | Audio processing for voice messages | `choco install ffmpeg` |
| **Git** | Latest | Clone repository & version control | `choco install git` |
| **NSSM** | Latest | Windows service manager (auto-start) | `choco install nssm` |
| **Chocolatey** | Latest | Windows package manager | See installation below |

#### Python Packages (Installed Automatically)

| Package | Version | Purpose |
|---------|---------|---------|
| `python-telegram-bot` | ≥20.0 | Telegram Bot API integration |
| `openai` | ≥1.0.0 | OpenAI API (GPT, Whisper, Embeddings) |
| `langchain` | ≥0.1.0 | RAG framework and document processing |
| `langchain-openai` | ≥0.0.5 | LangChain OpenAI integration |
| `langchain-community` | ≥0.0.20 | Community document loaders |
| `chromadb` | ≥0.4.0 | Vector database for embeddings |
| `pypdf` | ≥3.0.0 | PDF text extraction |
| `pymupdf` | ≥1.23.0 | Advanced PDF processing + images |
| `python-dotenv` | ≥1.0.0 | Environment variable loading |
| `pydub` | ≥0.25.0 | Audio file processing |
| `fastapi` | ≥0.109.0 | WhatsApp webhook server |
| `uvicorn` | ≥0.27.0 | ASGI server for FastAPI |
| `httpx` | ≥0.26.0 | Async HTTP client for WhatsApp API |

---

### 🌐 Network Requirements

#### Outbound Connections (Server → Internet)

| Destination | Port | Protocol | Purpose |
|-------------|------|----------|---------|
| `api.telegram.org` | 443 | HTTPS | Telegram Bot API |
| `api.openai.com` | 443 | HTTPS | OpenAI API (GPT, Whisper, Embeddings) |
| `graph.facebook.com` | 443 | HTTPS | WhatsApp Business API (if using) |

> ✅ **No special firewall rules needed** for outbound traffic - standard HTTPS works.

#### Inbound Connections (Internet → Server)

| Port | Protocol | Purpose | Required? |
|------|----------|---------|-----------|
| **3389** | RDP | Remote Desktop access | ✅ Yes (for management) |
| **5000** | TCP | WhatsApp webhook endpoint | ⚠️ Only if using WhatsApp |
| **80** | HTTP | Optional - for health checks | ❌ Optional |
| **443** | HTTPS | Optional - for SSL webhook | ❌ Optional |

> 💡 **Telegram Bot Note**: The Telegram bot uses **polling mode** (server calls Telegram), so no inbound ports are needed for Telegram. Only WhatsApp requires an inbound webhook.

---

### 📊 Estimated Monthly Costs

#### AWS EC2 Windows Pricing (US East Region)

| Instance | vCPU | RAM | On-Demand | 1-Year Reserved | 3-Year Reserved |
|----------|------|-----|-----------|-----------------|-----------------|
| t2.small | 1 | 2 GB | ~$25/month | ~$15/month | ~$10/month |
| t2.medium | 2 | 4 GB | ~$50/month | ~$30/month | ~$20/month |
| t2.large | 2 | 8 GB | ~$100/month | ~$60/month | ~$40/month |
| t3.medium | 2 | 4 GB | ~$45/month | ~$27/month | ~$18/month |

#### Additional AWS Costs

| Component | Cost | Notes |
|-----------|------|-------|
| **EBS Storage (gp3)** | $0.08/GB/month | 50 GB = ~$4/month |
| **Data Transfer Out** | $0.09/GB | First 100 GB/month free |
| **Elastic IP** | Free if attached | $3.65/month if unused |

#### Total Estimated Monthly Cost

| Usage Level | Recommended Instance | Total Cost |
|-------------|---------------------|------------|
| **Light** (<50 users) | t2.small | ~$30-35/month |
| **Medium** (50-200 users) | t2.medium | ~$55-60/month |
| **Heavy** (200+ users) | t2.large | ~$105-115/month |

---

### 🔑 External API Requirements

Before deployment, you'll need:

| API | Where to Get | Cost |
|-----|--------------|------|
| **Telegram Bot Token** | [@BotFather](https://t.me/botfather) on Telegram | Free |
| **OpenAI API Key** | [platform.openai.com](https://platform.openai.com) | Pay-per-use (~$0.002/1K tokens for gpt-4o-mini) |
| **WhatsApp Business API** | [Meta Developer Console](https://developers.facebook.com) | Free tier available (1000 conversations/month) |

#### OpenAI API Cost Estimates

| API | Model | Cost | Typical Usage |
|-----|-------|------|---------------|
| **Chat Completions** | gpt-4o-mini | $0.15/1M input, $0.60/1M output | ~$0.001 per message |
| **Embeddings** | text-embedding-3-small | $0.02/1M tokens | ~$0.50 for 10,000 document chunks |
| **Whisper** | whisper-1 | $0.006/minute | ~$0.01 per voice message |

> 💡 **Estimated OpenAI cost**: For a bot handling ~100 messages/day with some voice messages, expect ~$5-15/month in API costs.

---

### 📈 Scaling Recommendations

| Users | Messages/Day | Recommended Setup |
|-------|--------------|-------------------|
| 1-50 | <100 | t2.small, single instance |
| 50-200 | 100-500 | t2.medium, single instance |
| 200-500 | 500-2000 | t2.large, consider load balancing |
| 500+ | 2000+ | Multiple instances, Redis for session, PostgreSQL for data |

---

### ✅ Pre-Deployment Checklist

Before you begin deployment, ensure you have:

- [ ] **AWS Account** (or other VPS provider account)
- [ ] **Telegram Bot Token** from @BotFather
- [ ] **OpenAI API Key** with credits loaded
- [ ] **Your PDF/TXT documents** ready to upload
- [ ] **RDP Client** (Windows: built-in, Mac: Microsoft Remote Desktop)
- [ ] **WhatsApp Business API credentials** (optional, for WhatsApp bot)

---

### 🚀 Step-by-Step Windows VPS Deployment

#### Step 1: Launch Windows EC2 Instance

1. Go to [AWS Console](https://console.aws.amazon.com/ec2)
2. Click **Launch Instance**
3. Configure:
   - **Name:** `juspaid-tgbot`
   - **AMI:** Microsoft Windows Server 2022 Base
   - **Instance Type:** t2.medium (recommended)
   - **Key Pair:** Create or select existing (for RDP password)
   - **Security Group:** Allow RDP (3389), HTTP (80), Custom TCP (5000)
4. Click **Launch Instance**

#### Step 2: Connect to Your Server

1. Get Windows Administrator password:
   - Select instance → Actions → Security → Get Windows Password
   - Upload your .pem key file
   - Decrypt password
2. Connect via **Remote Desktop (RDP)**:
   - Use the Public IP and Administrator credentials

#### Step 3: Install Required Software

Open **PowerShell as Administrator** and run:

```powershell
# Install Chocolatey (package manager)
Set-ExecutionPolicy Bypass -Scope Process -Force
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Restart PowerShell, then install dependencies
choco install python310 git ffmpeg -y

# Refresh environment variables
refreshenv

# Verify installations
python --version   # Should be 3.10+
ffmpeg -version    # Should show FFmpeg version
git --version      # Should show Git version
```

#### Step 4: Clone and Setup Project

```powershell
# Navigate to installation directory
cd C:\
mkdir Apps
cd Apps

# Clone your repository
git clone <your-repo-url> tgbot
cd tgbot

# Install uv (Fast Python Package Installer)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Install dependencies and create environment
uv sync
```

#### Step 5: Configure Environment

```powershell
# Create .env file (use Notepad or VS Code)
notepad .env
```

Add your configuration:
```
TELEGRAM_BOT_TOKEN=your_telegram_token
OPENAI_API_KEY=your_openai_key
WHATSAPP_PHONE_NUMBER_ID=your_whatsapp_id
WHATSAPP_ACCESS_TOKEN=your_whatsapp_token
WHATSAPP_VERIFY_TOKEN=your_verify_token
```

#### Step 6: Upload Documents & Run Ingestion

1. Copy your PDF/TXT files to `C:\Apps\tgbot\docs\` via RDP file transfer
2. Run ingestion:

```powershell
cd C:\Apps\tgbot
uv run ingest.py
```

#### Step 7: Install NSSM (Windows Service Manager)

```powershell
# Download NSSM
choco install nssm -y

# Or download manually from: https://nssm.cc/download
```

#### Step 8: Create Windows Service (Auto-start)

```powershell
# Create Telegram Bot Service
nssm install JuspaidTelegramBot "C:\Apps\tgbot\.venv\Scripts\python.exe" "C:\Apps\tgbot\main.py"
nssm set JuspaidTelegramBot AppDirectory "C:\Apps\tgbot"
nssm set JuspaidTelegramBot DisplayName "Juspaid Telegram RAG Bot"
nssm set JuspaidTelegramBot Description "Telegram chatbot for Juspaid Real Estate"
nssm set JuspaidTelegramBot Start SERVICE_AUTO_START
nssm set JuspaidTelegramBot AppStdout "C:\Apps\tgbot\logs\telegram_stdout.log"
nssm set JuspaidTelegramBot AppStderr "C:\Apps\tgbot\logs\telegram_stderr.log"

# Create logs directory
mkdir C:\Apps\tgbot\logs

# Start the service
nssm start JuspaidTelegramBot

# Check status
nssm status JuspaidTelegramBot
```

#### Step 9: (Optional) WhatsApp Bot Service

```powershell
# Create WhatsApp Bot Service
nssm install JuspaidWhatsAppBot "C:\Apps\tgbot\.venv\Scripts\python.exe" "C:\Apps\tgbot\whatsapp_main.py"
nssm set JuspaidWhatsAppBot AppDirectory "C:\Apps\tgbot"
nssm set JuspaidWhatsAppBot DisplayName "Juspaid WhatsApp RAG Bot"
nssm set JuspaidWhatsAppBot Start SERVICE_AUTO_START
nssm set JuspaidWhatsAppBot AppStdout "C:\Apps\tgbot\logs\whatsapp_stdout.log"
nssm set JuspaidWhatsAppBot AppStderr "C:\Apps\tgbot\logs\whatsapp_stderr.log"

# Start the service
nssm start JuspaidWhatsAppBot
```

#### Step 10: Configure Windows Firewall

```powershell
# Allow WhatsApp webhook port (if using WhatsApp)
New-NetFirewallRule -DisplayName "WhatsApp Bot Webhook" -Direction Inbound -Port 5000 -Protocol TCP -Action Allow
```

---

### 🔧 Managing Windows Services

```powershell
# View all Juspaid services
Get-Service *Juspaid*

# Stop service
nssm stop JuspaidTelegramBot

# Start service
nssm start JuspaidTelegramBot

# Restart service
nssm restart JuspaidTelegramBot

# View logs (live)
Get-Content C:\Apps\tgbot\logs\telegram_stdout.log -Wait

# Edit service configuration
nssm edit JuspaidTelegramBot

# Remove service (if needed)
nssm remove JuspaidTelegramBot confirm
```

---

### 📋 Quick Reference: Windows vs Linux Commands

| Task | Windows (PowerShell) | Linux |
|------|---------------------|-------|
| Activate venv | `.\venv\Scripts\Activate.ps1` | `source venv/bin/activate` |
| Install service | `nssm install ServiceName` | `systemctl enable servicename` |
| Start service | `nssm start ServiceName` | `systemctl start servicename` |
| View logs | `Get-Content log.txt -Wait` | `journalctl -u servicename -f` |
| Check service | `Get-Service ServiceName` | `systemctl status servicename` |

---

## 🔄 Alternative Deployment Options

### Option 1: Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.10-slim

# Install FFmpeg
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Run the bot
CMD ["python", "main.py"]
```

```bash
# Build and run
docker build -t juspaid-tgbot .
docker run -d --env-file .env --name tgbot juspaid-tgbot
```

### Option 2: Deploy to Render.com (Free Tier)

1. Push code to GitHub
2. Go to [render.com](https://render.com)
3. Create new **Background Worker**
4. Connect GitHub repo
5. Set environment variables
6. Deploy!

### Option 3: Deploy to Railway.app

1. Push code to GitHub  
2. Go to [railway.app](https://railway.app)
3. Create new project from GitHub
4. Add environment variables
5. Deploy automatically!

---

## 🛠️ Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message + contact button |
| `/clear` | Clear conversation history |
| `/status` | Check system status |

---

## ⚙️ Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | Required | Bot token from @BotFather |
| `OPENAI_API_KEY` | Required | OpenAI API key |
| `OPENAI_CHAT_MODEL` | gpt-4o-mini | Chat completion model |
| `OPENAI_EMBEDDING_MODEL` | text-embedding-3-small | Embedding model |
| `OPENAI_WHISPER_MODEL` | whisper-1 | Audio transcription |
| `CHUNK_SIZE` | 1000 | Document chunk size |
| `CHUNK_OVERLAP` | 200 | Chunk overlap |
| `TOP_K_RESULTS` | 4 | Retrieved documents |
| `MAX_CONVERSATION_HISTORY` | 10 | Memory limit |

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| "Vector store not found" | Run `python ingest.py` |
| "No documents found" | Add PDF/TXT files to `docs/` |
| Voice messages fail | Install FFmpeg |
| Bot not responding | Check logs: `sudo journalctl -u tgbot -f` |
| High memory usage | Reduce `TOP_K_RESULTS` or use smaller model |

---

## 📊 Monitoring

```bash
# View live logs
sudo journalctl -u tgbot -f

# Check memory/CPU usage
htop

# Disk usage
df -h

# Check process
ps aux | grep python
```

---

## 🔐 Security Recommendations

1. **Never commit `.env`** - Keep API keys secure
2. **Use AWS Security Groups** - Only allow necessary ports
3. **Enable UFW firewall** - `sudo ufw allow ssh && sudo ufw enable`
4. **Regular updates** - `sudo apt update && sudo apt upgrade`
5. **Use SSH keys** - Disable password authentication

---

## 📚 Technology Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| Telegram | python-telegram-bot v20+ |
| WhatsApp | FastAPI + httpx |
| LLM | OpenAI GPT-4o-mini |
| Embeddings | text-embedding-3-small |
| Transcription | OpenAI Whisper |
| Vector DB | ChromaDB |
| Document Loading | LangChain + PyMuPDF |

---

## 📄 License

MIT License - © 2024 Juspaid Real Estate

---

## 🆘 Support

For technical issues, contact the development team or raise an issue in the repository.
