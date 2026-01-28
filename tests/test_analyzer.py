import json
from unittest.mock import MagicMock
from datetime import datetime, timezone

from ytfactcheck.analysis.analyzer import analyze_video, format_transcript_with_timestamps
from ytfactcheck.models import Video


def test_format_transcript_with_timestamps():
    segments = [
        {"start": 0, "text": "Hello"},
        {"start": 65, "text": "World"},
    ]
    result = format_transcript_with_timestamps(segments)
    assert "[00:00] Hello" in result
    assert "[01:05] World" in result


def test_analyze_video_no_issues():
    llm = MagicMock()
    llm.query.return_value = json.dumps({"issues": [], "summary": "No issues."})

    video = Video(
        video_id="test", title="Test", channel="Ch",
        watched_at=datetime.now(timezone.utc),
        language="en",
        segments=[{"start": 0, "text": "Hello"}],
    )
    result = analyze_video(video, llm, verify_claims=False)
    assert len(result.issues) == 0
    assert result.summary == "No issues."
