from ytfactcheck.llm.base import LLMBackend
from ytfactcheck.models import Video

CLASSIFICATION_PROMPT = """Classify this YouTube video as either "ANALYZE" or "SKIP".

ANALYZE if the video is:
- Political news or commentary
- Economic news or analysis
- Technology news or industry analysis
- Educational content about current events
- Documentary or investigative journalism

SKIP if the video is:
- TV series, movies, or movie reviews
- Music or music videos
- Gaming content (let's plays, streams, reviews)
- Personal vlogs or lifestyle content
- Comedy or entertainment sketches
- Sports coverage
- Cooking or DIY tutorials
- Pure product reviews (not tech industry analysis)

Video Title: {title}
Channel: {channel}
First 60 seconds transcript: {transcript_preview}

Respond with ONLY "ANALYZE" or "SKIP" and nothing else."""


def classify_video(
    video: Video, transcript_preview: str, llm: LLMBackend
) -> bool:
    """Returns True if video should be analyzed."""
    prompt = CLASSIFICATION_PROMPT.format(
        title=video.title,
        channel=video.channel,
        transcript_preview=transcript_preview[:1000],
    )
    response = llm.query(prompt).strip().upper()
    return response == "ANALYZE"
