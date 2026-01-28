import os
from ytfactcheck.input.takeout import parse_takeout, extract_video_id


FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def test_extract_video_id():
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/watch?v=abc123def45") == "abc123def45"
    assert extract_video_id("https://example.com") is None


def test_parse_takeout():
    path = os.path.join(FIXTURES_DIR, "sample_takeout.json")
    videos = parse_takeout(path, days_back=30)
    # Should skip YouTube Music entry
    assert len(videos) == 2
    assert videos[0].title == "The Economy Is About to Change Forever"
    assert videos[0].channel == "Economics Explained"
    assert videos[1].title == "Funny Cat Compilation 2026"
