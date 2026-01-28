import json
import re
from datetime import datetime, timedelta, timezone

from ytfactcheck.models import Video


def extract_video_id(url: str) -> str | None:
    match = re.search(r"[?&]v=([a-zA-Z0-9_-]{11})", url)
    return match.group(1) if match else None


def parse_takeout(filepath: str, days_back: int = 7) -> list[Video]:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    videos = []
    seen_ids = set()

    for item in data:
        if item.get("header") != "YouTube":
            continue
        if "titleUrl" not in item:
            continue

        watched_at = datetime.fromisoformat(item["time"].replace("Z", "+00:00"))
        if watched_at < cutoff:
            continue

        video_id = extract_video_id(item["titleUrl"])
        if not video_id or video_id in seen_ids:
            continue

        seen_ids.add(video_id)
        title = item.get("title", "")
        if title.startswith("Watched "):
            title = title[len("Watched "):]

        subtitles = item.get("subtitles", [])
        channel = subtitles[0].get("name", "Unknown") if subtitles else "Unknown"

        videos.append(Video(
            video_id=video_id,
            title=title,
            channel=channel,
            watched_at=watched_at,
        ))

    return videos
