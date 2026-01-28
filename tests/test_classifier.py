from unittest.mock import MagicMock
from datetime import datetime, timezone

from ytfactcheck.analysis.classifier import classify_video
from ytfactcheck.models import Video


def test_classify_analyze():
    llm = MagicMock()
    llm.query.return_value = "ANALYZE"
    video = Video(video_id="test", title="Breaking News", channel="CNN", watched_at=datetime.now(timezone.utc))
    assert classify_video(video, "Today we discuss the economy...", llm) is True


def test_classify_skip():
    llm = MagicMock()
    llm.query.return_value = "SKIP"
    video = Video(video_id="test", title="Funny Cats", channel="Cats", watched_at=datetime.now(timezone.utc))
    assert classify_video(video, "Look at this cute cat...", llm) is False
