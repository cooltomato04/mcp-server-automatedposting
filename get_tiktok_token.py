import requests
import urllib.parse
import os
import hashlib
import secrets
import base64
import json
import random
import string

print("🎵 TikTok OAuth 2.0 Token Generator 🎵")
print("-" * 40)
print("1. Go to your TikTok Developer Portal (https://developers.tiktok.com/)")
print("2. Create an App or open your existing one.")
print("3. Ensure your app has the 'video.publish' scope added.")
print("4. Add this exact Redirect URI to your app's Login settings: https://localhost:8080/callback")
print("-" * 40)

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

CLIENT_KEY = os.getenv("TIKTOK_CLIENT_KEY", "")
CLIENT_SECRET = os.getenv("TIKTOK_CLIENT_SECRET", "")

if not CLIENT_KEY or "YOUR_" in CLIENT_KEY:
    CLIENT_KEY = input("Enter your TikTok Client Key: ").strip()
else:
    print(f"Loaded TikTok Client Key from environment: {CLIENT_KEY}")

if not CLIENT_SECRET or "YOUR_" in CLIENT_SECRET:
    CLIENT_SECRET = input("Enter your TikTok Client Secret: ").strip()
else:
    print("Loaded TikTok Client Secret from environment.")
REDIRECT_URI = "https://localhost:8080/callback"
# scopes for Direct Post
SCOPES = "video.publish"

# PKCE (Proof Key for Code Exchange) - TikTok requires this now
# Generate purely alphanumeric verifier to avoid any URL encoding bugs on TikTok's side
code_verifier = "".join(random.choices(string.ascii_letters + string.digits, k=64))
code_challenge = hashlib.sha256(code_verifier.encode('utf-8')).hexdigest()

# 1. Generate Auth URL
auth_url_params = {
    "client_key": CLIENT_KEY,
    "response_type": "code",
    "scope": SCOPES,
    "redirect_uri": REDIRECT_URI,
    "state": "token_generation_state",
    "code_challenge": code_challenge,
    "code_challenge_method": "S256"
}

auth_url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(auth_url_params)

print(f"\n✅ Step 1: Open this URL in your web browser:")
print(f"\n{auth_url}\n")
print("Log in to the TikTok account you want to post to, and authorize the app.")
print("After you click Authorize, your browser will redirect you to a page that starts with 'https://localhost:8080/callback' (it might say 'Site cannot be reached', that's fine!)")

print("\n✅ Step 2: Look at the URL in your browser's address bar after the redirect.")
print("It should look something like: https://localhost:8080/callback?code=YOUR_OAUTH_CODE&state=...")
redirected_url = input("\nPaste the FULL URL you were redirected to here: ").strip()

try:
    # 2. Extract the code from the URL
    parsed_url = urllib.parse.urlparse(redirected_url)
    query_params = urllib.parse.parse_qs(parsed_url.query)
    
    if "code" not in query_params:
        print("❌ Could not find the 'code' parameter in the URL you pasted. Please try again.")
        exit(1)
        
    auth_code = query_params["code"][0]
    
    # 3. Exchange code for Access Token
    print("\n🔍 Exchanging code for Access Token...")
    token_url = "https://open.tiktokapis.com/v2/oauth/token/"
    
    token_data = {
        "client_key": CLIENT_KEY,
        "client_secret": CLIENT_SECRET,
        "code": auth_code,
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI,
        "code_verifier": code_verifier
    }
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded"
    }
    
    response = requests.post(token_url, data=token_data, headers=headers)
    
    if response.status_code == 200:
        response_json = response.json()
        print(f"\n🔍 RAW JSON RESPONSE:\n{json.dumps(response_json, indent=2)}\n")
        
        access_token = response_json.get("access_token")
        refresh_token = response_json.get("refresh_token")
        
        print("\n✅ Success! Here are your tokens:")
        print("-" * 40)
        print(f"🔑 TIKTOK_ACCESS_TOKEN:\n{access_token}")
        print("-" * 40)
        print(f"🔄 Refresh Token:\n{refresh_token}")
        print("-" * 40)
        
        # Save automatically to tiktok_token.json
        tiktok_tokens = {
            "access_token": access_token,
            "refresh_token": refresh_token
        }
        with open("tiktok_token.json", "w") as f:
            json.dump(tiktok_tokens, f, indent=2)
            
        print("\n🎉 Generated tokens automatically saved to 'tiktok_token.json'!")
        print("Your TikTok integration is ready to go!")
        
    else:
        print(f"\n❌ Failed to get token. Status Code: {response.status_code}")
        print(f"Response: {response.text}")

except Exception as e:
    print(f"\n❌ An error occurred: {str(e)}")
