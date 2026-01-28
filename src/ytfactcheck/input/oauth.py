import os
from datetime import datetime, timedelta, timezone

from ytfactcheck.models import Video


def run_oauth_flow():
    from google_auth_oauthlib.flow import InstalledAppFlow

    scopes = ["https://www.googleapis.com/auth/youtube.readonly"]
    flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", scopes)
    credentials = flow.run_local_server(port=0)
    return credentials


def get_credentials():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    token_path = ".youtube_token"
    scopes = ["https://www.googleapis.com/auth/youtube.readonly"]

    if os.path.exists(token_path):
        with open(token_path, "r") as f:
            refresh_token = f.read().strip()
        # Load client secrets for client_id/client_secret
        import json
        with open("client_secrets.json", "r") as f:
            secrets = json.load(f)
        installed = secrets.get("installed", secrets.get("web", {}))
        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=installed["client_id"],
            client_secret=installed["client_secret"],
            scopes=scopes,
        )
        return creds

    creds = run_oauth_flow()
    with open(token_path, "w") as f:
        f.write(creds.refresh_token)
    return creds


def fetch_oauth_history(days_back: int = 7) -> list[Video]:
    from googleapiclient.discovery import build

    credentials = get_credentials()
    youtube = build("youtube", "v3", credentials=credentials)

    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    videos = []
    page_token = None

    while True:
        request = youtube.activities().list(
            part="snippet,contentDetails",
            mine=True,
            maxResults=50,
            pageToken=page_token,
        )
        response = request.execute()

        for item in response.get("items", []):
            if item["snippet"]["type"] != "upload":
                continue
            published = datetime.fromisoformat(
                item["snippet"]["publishedAt"].replace("Z", "+00:00")
            )
            if published < cutoff:
                return videos

            video_id = item["contentDetails"].get("upload", {}).get("videoId")
            if not video_id:
                continue

            videos.append(Video(
                video_id=video_id,
                title=item["snippet"]["title"],
                channel=item["snippet"]["channelTitle"],
                watched_at=published,
            ))

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return videos
