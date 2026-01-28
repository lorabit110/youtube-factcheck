from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Video:
    video_id: str
    title: str
    channel: str
    watched_at: datetime
    transcript: str = ""
    language: str = ""
    segments: list = field(default_factory=list)


@dataclass
class Issue:
    timestamp: str
    claim: str
    issue_type: str
    problem: str
    verification_query: str
    evidence: str = ""


@dataclass
class VideoResult:
    video_id: str
    title: str
    channel: str
    issues: list[Issue] = field(default_factory=list)
    summary: str = ""


@dataclass
class Aggregation:
    conflicts: list[dict] = field(default_factory=list)
    channel_summary: list[dict] = field(default_factory=list)
    patterns: list[dict] = field(default_factory=list)


@dataclass
class AnalysisError:
    title: str
    reason: str


@dataclass
class AnalysisResults:
    videos: list[VideoResult] = field(default_factory=list)
    aggregation: Aggregation = field(default_factory=Aggregation)
    errors: list[AnalysisError] = field(default_factory=list)
