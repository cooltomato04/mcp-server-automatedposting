import os
import glob
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build

CLIENT_SECRETS_FILE = glob.glob("client_secret*.json")[0]
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']

def get_authenticated_service():
    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, SCOPES)
    credentials = flow.run_local_server(port=0)
    
    with open('token.json', 'w') as token:
        token.write(credentials.to_json())
        
    print(f"\n✅ Successfully saved token to 'token.json'!")
    print(f"Token: {credentials.token}\n")

if __name__ == '__main__':
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
    get_authenticated_service()
