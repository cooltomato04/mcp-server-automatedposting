from fastmcp import FastMCP
import requests
import json
import time
import tweepy
import os
import tempfile
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

mcp = FastMCP("LinkedIn Poster")

# ---------------------------------------------------
# 💾 Robust Env Loader Function (Fallback if python-dotenv isn't installed)
# ---------------------------------------------------
def load_env(dotenv_path=".env"):
    """
    Loads environment variables from a .env file.
    First tries to use python-dotenv, falls back to manual parsing.
    """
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

# Load environment variables on startup
load_env()

# ---------------------------------------------------
# 🔐 CONFIG — READ FROM ENVIRONMENT OR DOTENV FILE
# ---------------------------------------------------
# LinkedIn Credentials
ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN")
AUTHOR_URN = None # Will be fetched automatically

# Instagram Credentials
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN")
IG_USER_ID = os.getenv("IG_USER_ID")

# Facebook Credentials
FB_ACCESS_TOKEN = os.getenv("FB_ACCESS_TOKEN")
FB_PAGE_ID = os.getenv("FB_PAGE_ID")

# X (Twitter) Credentials
X_API_KEY = os.getenv("X_API_KEY")
X_API_SECRET = os.getenv("X_API_SECRET")
X_ACCESS_TOKEN = os.getenv("X_ACCESS_TOKEN")
X_ACCESS_SECRET = os.getenv("X_ACCESS_SECRET")

# YouTube Credentials
YOUTUBE_ACCESS_TOKEN = os.getenv("YOUTUBE_ACCESS_TOKEN")

# TikTok Credentials
TIKTOK_CLIENT_KEY = os.getenv("TIKTOK_CLIENT_KEY")
TIKTOK_CLIENT_SECRET = os.getenv("TIKTOK_CLIENT_SECRET")
# Uses tiktok_token.json generated via OAuth flow

# ---------------------------------------------------
# Helper to fetch Author URN on startup
# ---------------------------------------------------
def fetch_author_urn(access_token: str) -> str:
    """
    🔍 Fetches the LinkedIn Author URN using the access token.
    """
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    endpoint = "https://api.linkedin.com/v2/userinfo"
    response = requests.get(endpoint, headers=headers)
    print(f"Trying {endpoint}: Status {response.status_code}")

    if response.status_code == 200:
        user_data = response.json()
        print(f"Success with {endpoint}: {user_data}")
        if "sub" in user_data:
            return f"urn:li:person:{user_data['sub']}"

    raise Exception(f"❌ Failed to get URN on startup. Response: {response.text}")


# ---------------------------------------------------
# 🔹 Fetch LinkedIn Author URN
# ---------------------------------------------------
@mcp.tool()
def get_linkedin_author_urn() -> str:
    """
    🔍 Returns the LinkedIn Author URN for the configured access token.
    """
    if not AUTHOR_URN:
        return "❌ Author URN not initialized. Please check startup logs."
    return AUTHOR_URN


# ---------------------------------------------------
# 🔹 Create a LinkedIn Post (Text, Image, or Video)
# ---------------------------------------------------
@mcp.tool()
def create_linkedin_post(text: str, image_url: str = None, video_url: str = None, title: str = "API Upload") -> str:
    """
    🧠 Creates a new LinkedIn post. Can be text-only, or include an image or video.
    Provide ONLY ONE of image_url or video_url, not both.
    """
    if image_url and video_url:
        return "❌ Please provide either an image_url OR a video_url, not both."
        
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "LinkedIn-Version": "202304",
        "X-Restli-Protocol-Version": "2.0.0"
    }

    # ==========================================
    # 📝 Text Only Post
    # ==========================================
    if not image_url and not video_url:
        data = {
            "author": AUTHOR_URN,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": text},
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }
        url = "https://api.linkedin.com/v2/ugcPosts"
        response = requests.post(url, headers=headers, json=data)

        if response.status_code == 201:
            return f"✅ Text post created successfully!\n{json.dumps(response.json(), indent=2)}"
        return f"❌ Failed to create text post\nStatus Code: {response.status_code}\nResponse: {response.text}"

    # ==========================================
    # 🖼️🎥 Media Post (Image or Video)
    # ==========================================
    is_video = bool(video_url)
    media_url = video_url if is_video else image_url
    recipe = "urn:li:digitalmediaRecipe:feedshare-video" if is_video else "urn:li:digitalmediaRecipe:feedshare-image"
    media_content_type = "video/mp4" if is_video else "image/jpeg"
    share_media_category = "VIDEO" if is_video else "IMAGE"
    media_type_name = "Video" if is_video else "Image"

    # Step 1: Initialize upload
    init_url = "https://api.linkedin.com/v2/assets?action=registerUpload"
    init_body = {
        "registerUploadRequest": {
            "owner": AUTHOR_URN,
            "recipes": [recipe],
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent"
                }
            ]
        }
    }

    print(f"🔍 Initializing {media_type_name.lower()} upload...")
    init_response = requests.post(init_url, headers=headers, json=init_body)
    
    if init_response.status_code != 200:
        return f"❌ Failed to initialize {media_type_name.lower()} upload\nStatus: {init_response.status_code}\nResponse: {init_response.text}"

    init_data = init_response.json()
    upload_url = init_data["value"]["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
    asset_urn = init_data["value"]["asset"]

    print(f"🔍 {media_type_name} upload URL received, asset URN: {asset_urn}")

    # Step 2: Download and upload media
    print(f"🔍 Downloading {media_type_name.lower()}...")
    media_resp = requests.get(media_url, stream=is_video)
    if media_resp.status_code != 200:
        return f"❌ Failed to download {media_type_name.lower()} from URL: Status {media_resp.status_code}"

    upload_headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": media_content_type
    }
    
    print(f"🔍 Uploading {media_type_name.lower()} to LinkedIn...")
    upload_response = requests.put(upload_url, headers=upload_headers, data=media_resp.content)

    if upload_response.status_code not in [200, 201]:
        return f"❌ Failed to upload {media_type_name.lower()}\nStatus: {upload_response.status_code}\nResponse: {upload_response.text}"

    print(f"✅ {media_type_name} uploaded successfully, now creating post...")

    # Step 3: Create the post
    post_url = "https://api.linkedin.com/v2/ugcPosts"
    post_body = {
        "author": AUTHOR_URN,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text
                },
                "shareMediaCategory": share_media_category,
                "media": [
                    {
                        "status": "READY",
                        "description": {
                            "text": f"{media_type_name} uploaded via API"
                        },
                        "media": asset_urn,
                        "title": {
                            "text": title
                        }
                    }
                ]
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }

    post_response = requests.post(post_url, headers=headers, json=post_body)
    
    if post_response.status_code == 201:
        return f"✅ {media_type_name} uploaded AND posted successfully! 🎉\n📸 Asset URN: {asset_urn}\n📝 Post created and visible on your profile"
    else:
        return f"✅ {media_type_name} uploaded but failed to post\n📸 Asset URN: {asset_urn}\n❌ Post Error: {post_response.text}"


# ---------------------------------------------------
# � Create an Instagram Post (Image or Video)
# ---------------------------------------------------
@mcp.tool()
def create_instagram_post(image_url: str = None, video_url: str = None, caption: str = "") -> str:
    """
    📸 Creates a new Instagram post on the configured account.
    You MUST provide exactly ONE of: image_url OR video_url.
    Instagram API DOES NOT support text-only posts.
    """
    if not image_url and not video_url:
        return "❌ Instagram requires either an image_url or a video_url. Text-only posts are not supported."
        
    if image_url and video_url:
        return "❌ Please provide either an image_url OR a video_url, not both."
        
    is_video = bool(video_url)
    media_url = video_url if is_video else image_url
    media_type_name = "Video" if is_video else "Image"

    # Step 1: Create Media Container
    print(f"🔍 Creating Instagram {media_type_name.lower()} container...")
    container_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media"
    
    container_payload = {
        "caption": caption,
        "access_token": IG_ACCESS_TOKEN
    }
    
    if is_video:
        container_payload["media_type"] = "REELS"
        container_payload["video_url"] = media_url
    else:
        container_payload["image_url"] = media_url

    container_response = requests.post(container_url, data=container_payload)
    
    if container_response.status_code != 200:
        return f"❌ Failed to create {media_type_name.lower()} container\nStatus: {container_response.status_code}\nResponse: {container_response.text}"

    creation_id = container_response.json().get("id")
    print(f"✅ Container created successfully. ID: {creation_id}")
    
    # Step 1.5: Poll for video processing status
    if is_video:
        print("⏳ Waiting for Instagram to process the video...")
        status_url = f"https://graph.facebook.com/v21.0/{creation_id}?fields=status_code&access_token={IG_ACCESS_TOKEN}"
        
        max_attempts = 15
        for attempt in range(max_attempts):
            status_resp = requests.get(status_url)
            if status_resp.status_code == 200:
                status = status_resp.json().get("status_code")
                if status == "FINISHED":
                    print("✅ Video processing finished!")
                    break
                elif status == "ERROR":
                    return "❌ Instagram reported an error while processing the video."
                else:
                    print(f"   Status: {status}... waiting 3s (attempt {attempt + 1}/{max_attempts})")
            time.sleep(3)
        else:
            return "❌ Timeout: Video processing took too long on Instagram's end."
    
    # Step 2: Publish Media Container
    print(f"🔍 Publishing {media_type_name.lower()} to Instagram...")
    publish_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media_publish"
    
    publish_payload = {
        "creation_id": creation_id,
        "access_token": IG_ACCESS_TOKEN
    }
    
    publish_response = requests.post(publish_url, data=publish_payload)
    
    if publish_response.status_code == 200:
        post_id = publish_response.json().get("id")
        return f"✅ Instagram {media_type_name} posted successfully! 🎉\n📸 Post ID: {post_id}"
    else:
        return f"❌ Failed to publish {media_type_name.lower()}\nStatus: {publish_response.status_code}\nResponse: {publish_response.text}"


# ---------------------------------------------------
# 📘 Create a Facebook Page Post (Text, Image, or Video)
# ---------------------------------------------------
@mcp.tool()
def create_facebook_post(text: str = "", image_url: str = None, video_url: str = None) -> str:
    """
    📘 Creates a new Facebook post on the configured Facebook Page.
    Can include text, an image, or a video.
    Provide AT MOST ONE of: image_url OR video_url.
    """
    if image_url and video_url:
        return "❌ Please provide either an image_url OR a video_url, not both."

    if not text and not image_url and not video_url:
        return "❌ You must provide at least text, an image_url, or a video_url."

    # Step 1: Video Post
    if video_url:
        print("🔍 Publishing video to Facebook Page...")
        url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/videos"
        payload = {
            "file_url": video_url,
            "description": text,
            "access_token": FB_ACCESS_TOKEN
        }
        media_type = "Video"
        
    # Step 2: Image Post
    elif image_url:
        print("🔍 Publishing image to Facebook Page...")
        url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/photos"
        payload = {
            "url": image_url,
            "message": text,
            "access_token": FB_ACCESS_TOKEN
        }
        media_type = "Image"
        
    # Step 3: Text-Only Post
    else:
        print("🔍 Publishing text post to Facebook Page...")
        url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/feed"
        payload = {
            "message": text,
            "access_token": FB_ACCESS_TOKEN
        }
        media_type = "Text"

    response = requests.post(url, data=payload)
    
    if response.status_code == 200:
        post_id = response.json().get("id")
        return f"✅ Facebook {media_type} posted successfully! 🎉\n📘 Post ID: {post_id}"
    else:
        return f"❌ Failed to create Facebook {media_type.lower()} post\nStatus: {response.status_code}\nResponse: {response.text}"


# ---------------------------------------------------
# 🐦 Create an X (Twitter) Post (Text, Image, or Video)
# ---------------------------------------------------
@mcp.tool()
def create_x_post(text: str = "", image_url: str = None, video_url: str = None) -> str:
    """
    🐦 Creates a new X (Twitter) post.
    Can include text and an optional image or video.
    Provide AT MOST ONE of: image_url OR video_url.
    """
    if image_url and video_url:
        return "❌ Please provide either an image_url OR a video_url, not both."

    if not text and not image_url and not video_url:
        return "❌ You must provide at least text, an image_url, or a video_url."

    try:
        # V2 Client for posting tweets
        client = tweepy.Client(
            consumer_key=X_API_KEY,
            consumer_secret=X_API_SECRET,
            access_token=X_ACCESS_TOKEN,
            access_token_secret=X_ACCESS_SECRET
        )

        media_id = None
        media_url = video_url if video_url else image_url
        
        # If there's media, download it and upload via V1.1 API
        if media_url:
            print(f"🔍 Downloading media for X upload...")
            response = requests.get(media_url)
            if response.status_code != 200:
                return f"❌ Failed to download media from URL."
            
            temp_file = os.path.join(tempfile.gettempdir(), "x_upload_temp_media.mp4" if video_url else "x_upload_temp_media.jpg")
            with open(temp_file, "wb") as f:
                f.write(response.content)

            print("🔍 Uploading media to X (Twitter)...")
            # V1.1 Auth for Media Upload
            auth = tweepy.OAuth1UserHandler(X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET)
            api = tweepy.API(auth)
            
            # Use appropriate media type flag for video chunked upload
            if video_url:
                media = api.media_upload(temp_file, media_category="tweet_video")
            else:
                media = api.media_upload(temp_file, media_category="tweet_image")
                
            media_id = media.media_id
            os.remove(temp_file)
            
            # Wait for video processing if applicable
            if video_url:
                processing_info = media.processing_info
                while processing_info['state'] == 'pending' or processing_info['state'] == 'in_progress':
                    check_after = processing_info.get('check_after_secs', 3)
                    print(f"⏳ Waiting {check_after} seconds for video processing on X...")
                    time.sleep(check_after)
                    
                    status = api.get_media_upload_status(media_id)
                    processing_info = status.processing_info
                    
                if processing_info['state'] == 'failed':
                    return f"❌ X Video Processing Failed: {processing_info.get('error', 'Unknown Error')}"

        print("🔍 Creating Tweet...")
        if media_id:
            response = client.create_tweet(text=text, media_ids=[media_id])
        else:
            response = client.create_tweet(text=text)
            
        tweet_id = response.data['id']
        return f"✅ X (Twitter) post created successfully! 🎉\n🐦 Tweet ID: {tweet_id}"
        
    except Exception as e:
        return f"❌ Failed to create X post. Error: {str(e)}"


# ---------------------------------------------------
# 🎥 Create a YouTube Post (Video Upload)
# ---------------------------------------------------
@mcp.tool()
def create_youtube_post(video_url: str, title: str = "Uploaded via API", description: str = "", tags: str = "", category_id: str = "22", privacy_status: str = "private") -> str:
    """
    🎥 Uploads a video to YouTube.
    Parameters:
    - video_url: URL to the video file to upload.
    - title: The title of the video.
    - description: The description of the video.
    - tags: Comma-separated list of tags.
    - category_id: YouTube category ID (default 22 for People & Blogs).
    - privacy_status: 'public', 'private', or 'unlisted' (default 'private' for safety).
    """
    if not video_url:
        return "❌ video_url is required for YouTube uploads."

    try:
        # Step 1: Download the video
        print(f"🔍 Downloading video for YouTube upload...")
        response = requests.get(video_url, stream=True)
        if response.status_code != 200:
            return f"❌ Failed to download video from URL."
        
        temp_file = os.path.join(tempfile.gettempdir(), "yt_upload_temp_video.mp4")
        with open(temp_file, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        print("🔍 Authenticating with YouTube API...")
        # Load the credentials from the token.json file generated earlier
        credentials = Credentials.from_authorized_user_file("token.json", ["https://www.googleapis.com/auth/youtube.upload"])
        youtube = build("youtube", "v3", credentials=credentials)

        print("🔍 Uploading video to YouTube...")
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": [tag.strip() for tag in tags.split(",") if tag.strip()],
                "categoryId": category_id
            },
            "status": {
                "privacyStatus": privacy_status
            }
        }

        media = MediaFileUpload(temp_file, chunksize=-1, resumable=True)
        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media
        )
        
        response = request.execute()
        
        # Cleanup temp file
        os.remove(temp_file)
        
        video_id = response.get("id")
        return f"✅ YouTube video uploaded successfully! 🎉\n🎥 Video ID: {video_id}\n🔗 Link: https://youtu.be/{video_id}"
        
    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        return f"❌ Failed to upload YouTube video. Error: {str(e)}"


# ---------------------------------------------------
# 🎵 Create a TikTok Post (Video Upload)
# ---------------------------------------------------
@mcp.tool()
def create_tiktok_post(video_url: str, title: str = "Uploaded via API", privacy_level: str = "SELF_ONLY") -> str:
    """
    🎵 Uploads a video to TikTok.
    TikTok API strictly requires videos. Text or images are not supported.
    privacy_level defaults to SELF_ONLY (Private) for unaudited apps. (Options: PUBLIC_TO_EVERYONE, MUTUAL_FOLLOW_FRIENDS, SELF_ONLY)
    """
    if not video_url:
        return "❌ video_url is required for TikTok uploads."

    try:
        import json
        
        # Load tokens
        token_file = "tiktok_token.json"
        
        def load_tiktok_tokens():
            if not os.path.exists(token_file):
                raise Exception("tiktok_token.json not found. Please run the token generator script first.")
            with open(token_file, "r") as f:
                return json.load(f)
                
        def save_tiktok_tokens(tokens):
            with open(token_file, "w") as f:
                json.dump(tokens, f, indent=2)

        def refresh_tiktok_token(refresh_token):
            print("🔄 Refreshing TikTok Access Token...")
            token_url = "https://open.tiktokapis.com/v2/oauth/token/"
            token_data = {
                "client_key": TIKTOK_CLIENT_KEY,
                "client_secret": TIKTOK_CLIENT_SECRET,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token
            }
            resp = requests.post(token_url, data=token_data, headers={"Content-Type": "application/x-www-form-urlencoded"})
            if resp.status_code == 200:
                new_tokens = resp.json()
                # TikTok might return a new access token and a new refresh token
                tokens = load_tiktok_tokens()
                tokens["access_token"] = new_tokens.get("access_token", tokens["access_token"])
                tokens["refresh_token"] = new_tokens.get("refresh_token", tokens["refresh_token"])
                save_tiktok_tokens(tokens)
                return tokens["access_token"]
            else:
                raise Exception(f"Failed to refresh TikTok token: {resp.text}")

        # Step 1: Download the video
        print(f"🔍 Downloading video for TikTok upload...")
        response = requests.get(video_url, stream=True)
        if response.status_code != 200:
            return f"❌ Failed to download video from URL."
            
        video_size = int(response.headers.get('content-length', 0))
        if video_size <= 0:
            return "❌ Could not determine video size from URL, which is required by TikTok."
            
        temp_file = os.path.join(tempfile.gettempdir(), "tiktok_upload_temp_video.mp4")
        with open(temp_file, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        # Step 2: Initialize the upload
        print("🔍 Initializing TikTok upload...")
        init_url = "https://open.tiktokapis.com/v2/post/publish/video/init/"
        
        
        tokens = load_tiktok_tokens()
        access_token = tokens.get("access_token")
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8"
        }
        
        init_payload = {
            "post_info": {
                "title": title,
                "privacy_level": privacy_level,
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
                "video_cover_timestamp_ms": 1000
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": video_size,
                "chunk_size": video_size,
                "total_chunk_count": 1
            }
        }
        
        init_resp = requests.post(init_url, headers=headers, json=init_payload)
        
        # If unauthorized, try to refresh token and retry
        if init_resp.status_code == 401:
            access_token = refresh_tiktok_token(tokens.get("refresh_token"))
            headers["Authorization"] = f"Bearer {access_token}"
            init_resp = requests.post(init_url, headers=headers, json=init_payload)
            
        if init_resp.status_code != 200:
            os.remove(temp_file)
            return f"❌ Failed to initialize TikTok upload. Status: {init_resp.status_code}\nResponse: {init_resp.text}"
            
        init_data = init_resp.json()
        if init_data.get("error", {}).get("code") != "ok":
            os.remove(temp_file)
            return f"❌ TikTok API Error: {init_data.get('error', {}).get('message', str(init_data))}"
            
        upload_url = init_data["data"]["upload_url"]
        publish_id = init_data["data"]["publish_id"]
        
        # Step 3: Upload the video directly
        print("🔍 Uploading video file to TikTok...")
        with open(temp_file, "rb") as f:
            video_data = f.read()
            
        # The TikTok API expects a PUT request with the video bytes and Content-Range
        upload_headers = {
            "Content-Type": "video/mp4",
            "Content-Range": f"bytes 0-{video_size-1}/{video_size}"
        }
        
        upload_resp = requests.put(upload_url, headers=upload_headers, data=video_data)
        os.remove(temp_file)
        
        if upload_resp.status_code not in [200, 201]:
            return f"❌ Failed to upload file bytes to TikTok. Status: {upload_resp.status_code}\nResponse: {upload_resp.text}"
            
        return f"✅ TikTok video upload initiated successfully! 🎉\n🎵 Publish ID: {publish_id}\n(Note: TikTok processes and publishes videos asynchronously)"
        
    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        return f"❌ Failed to create TikTok post. Error: {str(e)}"

# ---------------------------------------------------
# 🚀 Run MCP Server
# ---------------------------------------------------
if __name__ == "__main__":
    if not ACCESS_TOKEN or "YOUR_" in ACCESS_TOKEN:
        print("❌ Please set your LINKEDIN_ACCESS_TOKEN in the .env file first!")
        exit(1)
        
    if not IG_ACCESS_TOKEN or "YOUR_" in IG_ACCESS_TOKEN or not IG_USER_ID or "YOUR_" in IG_USER_ID:
        print("⚠️ Warning: Instagram credentials not set in .env. The Instagram tool will fail if used.")
        
    if not FB_ACCESS_TOKEN or "YOUR_" in FB_ACCESS_TOKEN or not FB_PAGE_ID or "YOUR_" in FB_PAGE_ID:
        print("⚠️ Warning: Facebook credentials not set in .env. The Facebook tool will fail if used.")
        
    if not X_API_KEY or "YOUR_" in X_API_KEY or not X_ACCESS_TOKEN or "YOUR_" in X_ACCESS_TOKEN:
        print("⚠️ Warning: X (Twitter) credentials not set in .env. The X tool will fail if used.")
        
    if not TIKTOK_CLIENT_KEY or "YOUR_" in TIKTOK_CLIENT_KEY:
        print("⚠️ Warning: TikTok credentials not set in .env. The TikTok tool will fail if used.")
        
    print("🔄 Fetching LinkedIn Author URN...")
    AUTHOR_URN = fetch_author_urn(ACCESS_TOKEN)
    print(f"✅ Author URN fetched: {AUTHOR_URN}")

    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8012,
    )
