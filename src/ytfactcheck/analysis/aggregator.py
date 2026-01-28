import json

from ytfactcheck.llm.base import LLMBackend
from ytfactcheck.models import Aggregation, VideoResult

AGGREGATION_PROMPT = """You analyzed {n} videos. Here are the issues found:

{per_video_summaries}

Generate cross-video insights:

1. **Conflicting Claims**: Do any videos make contradictory claims about the same topic?
2. **Channel Summary**: Which channels had the most issues?
3. **Recurring Patterns**: Any misleading narratives appearing in multiple videos?

Return valid JSON only:
{{"conflicts": [{{"topic": "description", "video_a": {{"title": "", "claim": ""}}, "video_b": {{"title": "", "claim": ""}}, "analysis": "explanation"}}], "channel_summary": [{{"channel": "", "videos_analyzed": 0, "issues_found": 0, "common_problems": ""}}], "patterns": [{{"pattern": "", "videos": [""], "concern": ""}}]}}"""


def aggregate_results(
    video_results: list[VideoResult], llm: LLMBackend
) -> Aggregation:
    if len(video_results) < 2:
        # Build channel summary even for single video
        channel_summary = []
        for v in video_results:
            channel_summary.append({
                "channel": v.channel,
                "videos_analyzed": 1,
                "issues_found": len(v.issues),
                "common_problems": v.summary,
            })
        return Aggregation(channel_summary=channel_summary)

    summaries = []
    for v in video_results:
        issue_list = "; ".join(
            f"[{i.issue_type}] {i.claim}" for i in v.issues
        )
        summaries.append(
            f"Video: \"{v.title}\" (Channel: {v.channel})\n"
            f"Issues ({len(v.issues)}): {issue_list or 'None'}\n"
            f"Summary: {v.summary}"
        )

    prompt = AGGREGATION_PROMPT.format(
        n=len(video_results),
        per_video_summaries="\n\n".join(summaries),
    )

    response = llm.query(prompt)

    json_str = response.strip()
    if json_str.startswith("```"):
        lines = json_str.split("\n")
        json_str = "\n".join(lines[1:-1])

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        return Aggregation()

    return Aggregation(
        conflicts=data.get("conflicts", []),
        channel_summary=data.get("channel_summary", []),
        patterns=data.get("patterns", []),
    )
