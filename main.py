import os
import json
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import google.oauth2.credentials
from google.oauth2.credentials import Credentials
from googleapiclient.http import BatchHttpRequest
from dotenv import load_dotenv

load_dotenv()
GOOGLE_CLIENT_SECRETS_FILE = os.getenv("GOOGLE_CLIENT_SECRETS_FILE")

os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load client secrets (downloaded from Google Cloud)
GOOGLE_CLIENT_SECRETS_FILE = "client_secret.json"
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
REDIRECT_URI = "http://localhost:8000/auth/callback"

# Store credentials in memory for now (later: database)
user_credentials = {}

@app.get("/auth")
def auth():
    flow = Flow.from_client_secrets_file(
        GOOGLE_CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
    )
    auth_url, state = flow.authorization_url(
        access_type="offline",            # ensures refresh_token is issued
        include_granted_scopes="true",      # includes all requested scopes in the consent screen
        prompt="consent"                  # forces Google to show the consent screen each time
    )
    user_credentials["state"] = state
    return RedirectResponse(auth_url)

@app.get("/auth/callback")
def auth_callback(request: Request):
    state = user_credentials.get("state")
    flow = Flow.from_client_secrets_file(
        GOOGLE_CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
        state=state,
    )
    flow.fetch_token(authorization_response=str(request.url))
    creds = flow.credentials

    # Save creds properly
    user_credentials["creds"] = creds.to_json()
    return RedirectResponse(url="http://localhost:3000/")


@app.get("/emails")
def get_emails():
    if "creds" not in user_credentials:
        return {"error": "Not authenticated. Visit /auth first."}

    creds = Credentials.from_authorized_user_info(json.loads(user_credentials["creds"]))
    service = build("gmail", "v1", credentials=creds)

    # Fetch unread messages
    results = service.users().messages().list(
        userId="me", labelIds=["UNREAD"], maxResults=100
    ).execute()

    # Safely extract messages list
    messages = results.get("messages", [])  # <-- use .get() with default []

    output = []
    for m in messages:
        msg = service.users().messages().get(userId="me", id=m["id"]).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        output.append({
            "id": m["id"],
            "sender": headers.get("From"),
            "subject": headers.get("Subject"),
            "snippet": msg.get("snippet"),
        })

    return {"emails": output}