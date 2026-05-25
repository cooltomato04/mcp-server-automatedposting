import webbrowser
import requests
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
import json
import sys
import os

# -----------------------------------------------------
# 💾 Robust Env Loader Function (Fallback if python-dotenv isn't installed)
# -----------------------------------------------------
def load_env(dotenv_path=".env"):
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path)
        return
    except ImportError:
        pass
        
    if os.path.exists(dotenv_path):
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    os.environ[key] = val

load_env()

# =====================================================
# 🔐 CONFIG — LOAD FROM ENVIRONMENT OR DOTENV
# =====================================================

CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET")
REDIRECT_URI = "http://localhost:8000/callback"

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"

SCOPES = "openid profile w_member_social"

authorization_code = None


# =====================================================
# 🔹 Temporary Local HTTP Server
# =====================================================

class OAuthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global authorization_code

        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if "code" in params:
            authorization_code = params["code"][0]

            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()

            self.wfile.write(
                "Authorization successful. You may close this window."
                .encode("utf-8")
            )
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(
                "Authorization failed."
                .encode("utf-8")
            )

    # Silence default console logging
    def log_message(self, format, *args):
        return


def start_local_server():
    server = HTTPServer(("localhost", 8000), OAuthHandler)
    server.handle_request()


# =====================================================
# 🔹 Step 1 — Open LinkedIn Authorization Page
# =====================================================

def request_authorization():
    auth_url = (
        f"{AUTH_URL}?response_type=code"
        f"&client_id={CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&scope={SCOPES.replace(' ', '%20')}"
    )

    print("Opening browser for LinkedIn authorization...")
    webbrowser.open(auth_url)

    start_local_server()

    return authorization_code


# =====================================================
# 🔹 Step 2 — Exchange Code for Access Token
# =====================================================

def exchange_code_for_token(code):
    payload = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }

    response = requests.post(TOKEN_URL, data=payload)

    if response.status_code != 200:
        print("Failed to get access token")
        print("Status:", response.status_code)
        print("Response:", response.text)
        sys.exit(1)

    return response.json()


# =====================================================
# 🚀 MAIN
# =====================================================

if __name__ == "__main__":

    if not CLIENT_ID or "YOUR_" in CLIENT_ID:
        print("❌ Please set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET in the .env file first.")
        sys.exit(1)

    code = request_authorization()

    if not code:
        print("Authorization code not received.")
        sys.exit(1)

    print("Authorization code received.")

    token_data = exchange_code_for_token(code)

    print("\nAccess Token Generated Successfully:\n")
    print(json.dumps(token_data, indent=2))