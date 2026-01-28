class TranscriptError(Exception):
    pass


def get_transcript(
    video_id: str, preferred_languages: list[str] | None = None
) -> tuple[str, str, list]:
    """Returns (full_text, language_code, timestamped_segments)."""
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api._errors import (
        NoTranscriptFound,
        TranscriptsDisabled,
    )

    if preferred_languages is None:
        preferred_languages = ["en", "zh-Hans", "zh-Hant", "zh"]

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # Try manual transcripts first
        for lang in preferred_languages:
            try:
                transcript = transcript_list.find_manually_created_transcript([lang])
                segments = transcript.fetch()
                full_text = " ".join(seg["text"] for seg in segments)
                return full_text, lang, segments
            except NoTranscriptFound:
                continue

        # Fall back to auto-generated
        for lang in preferred_languages:
            try:
                transcript = transcript_list.find_generated_transcript([lang])
                segments = transcript.fetch()
                full_text = " ".join(seg["text"] for seg in segments)
                return full_text, lang, segments
            except NoTranscriptFound:
                continue

        # Last resort: any available transcript
        for transcript in transcript_list:
            segments = transcript.fetch()
            full_text = " ".join(seg["text"] for seg in segments)
            return full_text, transcript.language_code, segments

        raise TranscriptError("No transcript available")

    except TranscriptsDisabled:
        raise TranscriptError("Transcripts are disabled for this video")
    except Exception as e:
        raise TranscriptError(f"No transcript available: {e}")
