import json
import time

from ytfactcheck.llm.base import LLMBackend
from ytfactcheck.models import Issue, Video, VideoResult

ANALYSIS_PROMPT = """You are a fact-checker analyzing a YouTube video transcript. Identify misleading information, factual errors, and logical problems.

## Video Information
- Title: {title}
- Channel: {channel}
- Language: {language}

## Transcript (with timestamps)
{transcript_with_timestamps}

## Your Task

Analyze this transcript and identify up to {max_issues} issues. For each issue found:

1. **Timestamp**: Approximate time in video (MM:SS format)
2. **Original Claim**: Quote the relevant statement
3. **Issue Type**: One of: Factual Error, Logical Fallacy, Missing Context, Source Misrepresentation, Unsubstantiated Claim, Missing Stance
4. **Problem**: What's wrong or misleading
5. **Verification Needed**: What should be fact-checked

## Guidelines

- Focus on substantive issues, not minor imprecisions
- For contested topics where experts disagree, only flag if presented as absolute truth
- For "Missing Stance", identify important counter-arguments not mentioned
- Prioritize by significance — most consequential issues first

## Output Format

Return valid JSON only:
{{"issues": [{{"timestamp": "MM:SS", "claim": "quoted text", "issue_type": "type", "problem": "explanation", "verification_query": "what to search for"}}], "summary": "One paragraph overall assessment"}}

If no significant issues found, return: {{"issues": [], "summary": "No significant issues identified."}}"""


def format_transcript_with_timestamps(segments: list) -> str:
    lines = []
    for seg in segments:
        start = int(seg.get("start", 0))
        minutes, seconds = divmod(start, 60)
        lines.append(f"[{minutes:02d}:{seconds:02d}] {seg['text']}")
    return "\n".join(lines)


def analyze_video(
    video: Video,
    llm: LLMBackend,
    max_issues: int = 10,
    verify_claims: bool = True,
    delay_seconds: float = 2,
) -> VideoResult:
    transcript_text = format_transcript_with_timestamps(video.segments)

    prompt = ANALYSIS_PROMPT.format(
        title=video.title,
        channel=video.channel,
        language=video.language,
        transcript_with_timestamps=transcript_text,
        max_issues=max_issues,
    )

    response = llm.query(prompt)

    # Parse JSON from response (handle markdown code blocks)
    json_str = response.strip()
    if json_str.startswith("```"):
        lines = json_str.split("\n")
        json_str = "\n".join(lines[1:-1])

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        return VideoResult(
            video_id=video.video_id,
            title=video.title,
            channel=video.channel,
            summary="Failed to parse analysis response.",
        )

    issues = []
    for item in data.get("issues", []):
        issue = Issue(
            timestamp=item.get("timestamp", ""),
            claim=item.get("claim", ""),
            issue_type=item.get("issue_type", ""),
            problem=item.get("problem", ""),
            verification_query=item.get("verification_query", ""),
        )
        issues.append(issue)

    # Verify claims with web search
    if verify_claims and issues:
        for issue in issues:
            time.sleep(delay_seconds)
            try:
                issue.evidence = verify_issue(issue, llm)
            except Exception:
                issue.evidence = "Verification failed."

    return VideoResult(
        video_id=video.video_id,
        title=video.title,
        channel=video.channel,
        issues=issues,
        summary=data.get("summary", ""),
    )


def verify_issue(issue: Issue, llm: LLMBackend) -> str:
    prompt = f"""Verify this claim by searching the web:

Claim: {issue.claim}
Alleged problem: {issue.problem}
Search focus: {issue.verification_query}

Search for relevant sources and report:
1. What evidence supports or refutes the claim?
2. What credible sources did you find?
3. Is the claim accurate, inaccurate, misleading, or contested?

Be specific and cite sources."""

    return llm.query_with_web_search(prompt)
