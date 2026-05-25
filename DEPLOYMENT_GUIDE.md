# Deployment Guide: Moving the MCP Server

If you move the `linkedin_post_mcp` folder to a different location (like a company server, a Docker container, or just another laptop), here is exactly what you need to do to get it running smoothly.

---

## 1. Preparing the Files
Before moving the folder, do **not** copy the `.venv` folder or the `__pycache__` folder. These contain files compiled specifically for your Mac's architecture and current file paths!

**Files you MUST copy over:**
- `digital_marketing.py` (The main server code)
- `token.json` (Your Google/YouTube OAuth token)
- `tiktok_token.json` (Your TikTok auto-refresh token)

*(Optional: You can copy the `get_*_token.py` scripts and your Google `client_secret...json` file just in case you ever need them again, but they aren't strictly required for the server to run).*

---

## 2. Code Changes Required
Because we relied on `/tmp/` directories to process video and image downloads on your Mac, you need to ensure the new server has access to those temporary paths, or change them to something else.

In `digital_marketing.py`, search for `/tmp/` and change these temporary file locations if you are deploying to a Windows server or a restricted environment:

1. **X (Twitter)** (Line ~391 & ~407)
   - Change `temp_file = "/tmp/x_upload_temp_media.mp4"...`
2. **YouTube** (Line ~456 & ~480)
   - Change `temp_file = "/tmp/yt_upload_temp_video.mp4"`
3. **TikTok** (Line ~542 & ~586)
   - Change `temp_file = "/tmp/tiktok_upload_temp_video.mp4"`

*Tip: If deploying to Linux/Ubuntu, leaving them as `/tmp/...` is perfectly fine!*

---

## 3. Initializing the Virtual Environment
On the new server, open the terminal in the new `linkedin_post_mcp` directory and recreate the Python environment.

**Step 1: Create a new virtual environment**
```bash
python3 -m venv .venv
```

**Step 2: Activate the environment**
- **Mac/Linux:** `source .venv/bin/activate`
- **Windows:** `.venv\Scripts\activate`

**Step 3: Install the required dependencies**
Run this command to install all the tools we've been using:
```bash
pip install fastmcp requests tweepy google-api-python-client google-auth-oauthlib google-auth-httplib2
```

---

## 4. Running the Server

Once everything is installed, simply run the server just like you did locally:
```bash
python digital_marketing.py
```

Finally, don't forget that if you used `ngrok` or another tunnel to expose port `8012` to Dify, you will need to set that up on the new server as well, and update your Dify block with the new URL!
