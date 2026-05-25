# 🚀 OmniChannel Social Media Poster MCP Server

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![FastMCP](https://img.shields.io/badge/FastMCP-Active-green?logo=fastapi)](https://github.com/jina-ai/fastmcp)
[![GitHub License](https://img.shields.io/badge/license-MIT-purple)](LICENSE)
[![GitHub Readiness](https://img.shields.io/badge/GitHub-Ready-success?logo=github)](https://github.com/)

A premium, all-in-one **Model Context Protocol (MCP)** server designed to programmatically publish text, images, and video updates to **LinkedIn**, **Instagram**, **Facebook**, **X (Twitter)**, **YouTube**, and **TikTok** simultaneously. Perfect for orchestrating cross-platform digital marketing directly via AI workflows.

---

## ✨ Features

- **🌐 LinkedIn integration**: Complete text-only post and multi-media (image/video) upload with auto URN lookup on startup.
- **📸 Instagram automation**: Publish visually striking pictures or reels with captions directly to Instagram Business profiles.
- **📘 Facebook publishing**: Streamline updates, pictures, and video uploads directly onto Facebook Business pages.
- **🐦 X (Twitter) distribution**: Thread-safe media and text tweeting utilizing Twitter API v2 and v1.1 Media uploads with background video processing pooling.
- **🎥 YouTube uploads**: Direct programmatic video uploading with custom snippet categories, tags, descriptions, and visibility controls.
- **🎵 TikTok uploads**: Authentic direct publishing flow using TikTok OAuth v2 and chunk-based video binary upload.
- **🔐 Secure credentials**: 100% environment-file (`.env`) driven with zero risk of hardcoded credential leaks.
- **⚡ Cross-Platform**: Optimized paths and native temporary folders working flawlessly on macOS, Linux, and Windows.

---

## 🛠️ Tech Stack & Dependencies

- **Core Framework**: [FastMCP](https://github.com/jina-ai/fastmcp)
- **API Client Libraries**: `requests`, `tweepy`, `google-api-python-client`, `google-auth-oauthlib`, `google-auth-httplib2`
- **Configuration Management**: `python-dotenv` (with dynamic native fallback)

---

## 📁 Repository Structure

```
├── digital_marketing.py     # 🚀 Core MCP Server & Tool Definitions
├── get_token.py            # 🔑 LinkedIn OAuth token generator (local server)
├── get_tiktok_token.py     # 🎵 TikTok OAuth token generator & callback receiver
├── get_youtube_token.py    # 🎥 YouTube OAuth token generator
├── test_pkce_generation.py # 🧠 Helper for TikTok PKCE validation
├── DEPLOYMENT_GUIDE.md     # 📦 Server migration/deployment guide
├── .env.example            # 📋 Environment variables template
├── .gitignore              # 🛡️ Secure file exclusions (ignores credentials)
└── README.md               # 📖 Master documentation
```

---

## 🚀 Quick Start & Setup

### 1️⃣ Clone & Initialize Virtual Environment
```bash
git clone https://github.com/cooltomato04/mcp-server-automatedposting.git
cd mcp-server-automatedposting

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install required dependencies
pip install fastmcp requests tweepy google-api-python-client google-auth-oauthlib google-auth-httplib2 python-dotenv
```

### 2️⃣ Configure Environment Variables
Copy the `.env.example` file to create a local `.env` configuration:
```bash
cp .env.example .env
```
Open `.env` in your editor and input the target API credentials. 

> [!IMPORTANT]
> **Security Guard:** The `.gitignore` in this project is pre-configured to ignore `.env`, `token.json`, `tiktok_token.json`, and all `client_secret*.json` files. Your credentials will remain safely on your machine!

<details>
<summary><b>🔍 View Environment Variables Reference</b></summary>

```ini
# LinkedIn API Credentials
LINKEDIN_CLIENT_ID="your_client_id"
LINKEDIN_CLIENT_SECRET="your_client_secret"
LINKEDIN_ACCESS_TOKEN="your_access_token"

# Instagram API Credentials
IG_ACCESS_TOKEN="your_instagram_token"
IG_USER_ID="your_instagram_id"

# Facebook API Credentials
FB_ACCESS_TOKEN="your_facebook_page_token"
FB_PAGE_ID="your_facebook_page_id"

# X (Twitter) API Credentials
X_API_KEY="your_consumer_key"
X_API_SECRET="your_consumer_secret"
X_ACCESS_TOKEN="your_access_token"
X_ACCESS_SECRET="your_access_secret"

# TikTok API Credentials
TIKTOK_CLIENT_KEY="your_tiktok_client_key"
TIKTOK_CLIENT_SECRET="your_tiktok_client_secret"
```
</details>

---

## 🔑 Platform Authentication Workflows

### 🔹 LinkedIn Auth
Run `get_token.py` to spawn a local OAuth listener, sign in via LinkedIn, and acquire your token:
```bash
python get_token.py
```
Copy the printed Access Token and add it as `LINKEDIN_ACCESS_TOKEN` in your `.env`.

### 🔹 YouTube / Google Auth
1. Go to Google Cloud Console, enable **YouTube Data API v3**, and download your OAuth client secret JSON.
2. Save the file in the project folder matching the pattern `client_secret*.json`.
3. Run the authenticator to authorize your channel:
```bash
python get_youtube_token.py
```
This automatically produces `token.json` which the server uses for upload operations.

### 🔹 TikTok Auth
Run the custom terminal script to start the PKCE OAuth process:
```bash
python get_tiktok_token.py
```
Paste your redirection URL callback when prompted. The script automatically serializes your active session key and secure refresh token straight into `tiktok_token.json` for self-renewing operations.

---

## 🔌 Connecting to MCP Clients

To link this server with your favorite MCP client (such as Claude Desktop or Cursor), add this configuration block:

### Claude Desktop Configuration
Add this to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "omnichannel-poster": {
      "command": "python",
      "args": [
        "/absolute/path/to/mcp-server-automatedposting/digital_marketing.py"
      ],
      "env": {
        "PATH": "/absolute/path/to/mcp-server-automatedposting/.venv/bin:/usr/bin:/bin"
      }
    }
  }
}
```

> [!TIP]
> Ensure you change `/absolute/path/to/mcp-server-automatedposting/` to the actual physical path where the repository is saved on your system.

---

## 🛡️ License

Distributed under the **MIT License**. See `LICENSE` for details.
