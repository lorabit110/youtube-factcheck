# YouTube Fact-Checker Pipeline

## Design Document

**Version:** 1.1  
**Date:** January 2026  
**Purpose:** Open-source CLI tool to analyze YouTube watch history and identify misleading information, factual errors, and logical fallacies in political, economic, and technology news content.

---

## 1. Overview

### 1.1 Problem Statement

Political, economic, and technology news videos on YouTube frequently contain factual errors, logical fallacies, misleading framing, and one-sided narratives. Manually fact-checking this content is time-consuming and impractical for regular viewers.

### 1.2 Solution

A CLI tool that:
1. Reads YouTube watch history from Google Takeout export (or OAuth for automation)
2. Filters out entertainment content using LLM classification
3. Extracts and analyzes transcripts for misleading information
4. Generates an HTML report (or email digest for automated runs)

### 1.3 Design Goals

- **Easy to try:** Users can analyze their past week's videos in minutes with minimal setup
- **No API costs required:** Claude Max subscribers can use Claude Code as the LLM backend
- **Flexible:** Supports multiple LLM providers and input/output methods
- **Open source friendly:** Simple to fork, modify, and contribute to

---

## 2. Quick Start (User Experience)

```bash
# Install
git clone https://github.com/user/youtube-factchecker
cd youtube-factchecker
pip install -r requirements.txt

# Option A: Using Google Takeout (recommended for first-time use)
# 1. Go to takeout.google.com, export YouTube watch history
# 2. Extract the downloaded zip
# 3. Run:
python -m ytfactcheck analyze --takeout ~/Downloads/Takeout/YouTube/history/watch-history.json

# Option B: Using Claude Code (default, for Max subscribers)
python -m ytfactcheck analyze --takeout ./watch-history.json

# Option C: Using Claude API
export ANTHROPIC_API_KEY=sk-...
python -m ytfactcheck analyze --takeout ./watch-history.json --llm claude-api

# Output: Opens ./report.html in browser
```

---

## 3. System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         INPUT SOURCES                           │
├─────────────────────────────────────────────────────────────────┤
│  Google Takeout JSON          │  YouTube OAuth (for automation) │
│  (manual export, easy setup)  │  (requires API credentials)     │
└───────────────┬───────────────┴───────────────┬─────────────────┘
                │                               │
                ▼                               ▼
        ┌───────────────────────────────────────────┐
        │            Video List (last 7 days)       │
        └───────────────────┬───────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────────┐
        │         Content Filter (LLM classify)     │
        │    Skip: entertainment, music, gaming     │
        │    Keep: politics, economics, tech news   │
        └───────────────────┬───────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────────┐
        │         Transcript Extraction             │
        │         (youtube-transcript-api)          │
        └───────────────────┬───────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        LLM BACKENDS                             │
├─────────────────────────────────────────────────────────────────┤
│  Claude Code        │ Claude API │ OpenAI API │ Ollama (local) │
│  (Max subscribers)  │ (pay/use)  │ (pay/use)  │ (free/local)   │
└───────────────┬─────┴─────┬──────┴──────┬─────┴───────┬────────┘
                │           │             │             │
                └───────────┴──────┬──────┴─────────────┘
                                   │
                                   ▼
        ┌───────────────────────────────────────────┐
        │              Analysis Engine              │
        │   • Claim extraction & verification       │
        │   • Logical fallacy detection             │
        │   • Missing context identification        │
        │   • Web search for fact-checking          │
        └───────────────────┬───────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────────┐
        │           Cross-Video Aggregation         │
        │   • Conflicting claims across videos      │
        │   • Channel quality summary               │
        │   • Recurring misleading patterns         │
        └───────────────────┬───────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        OUTPUT OPTIONS                           │
├─────────────────────────────────────────────────────────────────┤
│  HTML Report (default)        │  Email Digest (for automation)  │
│  Opens in browser             │  SendGrid / SMTP                │
└─────────────────────────────────────────────────────────────────┘
```

### 3.1 Component Summary

| Component | Technology | Purpose |
|-----------|------------|---------|
| Input: Takeout | JSON parser | Parse Google Takeout export |
| Input: OAuth | YouTube Data API v3 | Fetch watch history (automation) |
| Content Filter | LLM | Classify videos as analyzable vs entertainment |
| Transcript | youtube-transcript-api | Pull captions/subtitles |
| LLM Backend | Claude Code / APIs / Ollama | Power analysis |
| Analysis Engine | LLM + web search | Identify issues in transcripts |
| Aggregator | LLM | Cross-video insights |
| Output: HTML | Jinja2 templates | Local report |
| Output: Email | SendGrid / SMTP | Automated digest |

---

## 4. Input Sources

### 4.1 Google Takeout (Default, Recommended)

**Why default:** No API credentials needed, works immediately, good for "try it out" experience.

**User steps:**
1. Go to [takeout.google.com](https://takeout.google.com)
2. Deselect all, then select only "YouTube and YouTube Music"
3. Under YouTube, select only "history" 
4. Export and download
5. Extract zip, locate `Takeout/YouTube and YouTube Music/history/watch-history.json`

**Takeout JSON format:**
```json
[
  {
    "header": "YouTube",
    "title": "Watched Video Title Here",
    "titleUrl": "https://www.youtube.com/watch?v=VIDEO_ID",
    "subtitles": [
      {
        "name": "Channel Name",
        "url": "https://www.youtube.com/channel/CHANNEL_ID"
      }
    ],
    "time": "2026-01-20T15:30:45.123Z",
    "products": ["YouTube"]
  }
]
```

**Parser implementation:**
```python
def parse_takeout(filepath: str, days_back: int = 7) -> list[Video]:
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    videos = []
    
    for item in data:
        # Skip YouTube Music, ads, etc.
        if item.get("header") != "YouTube":
            continue
        if "titleUrl" not in item:
            continue
            
        watched_at = datetime.fromisoformat(item["time"].replace("Z", "+00:00"))
        if watched_at < cutoff:
            continue
        
        video_id = extract_video_id(item["titleUrl"])
        if not video_id:
            continue
            
        videos.append(Video(
            video_id=video_id,
            title=item.get("title", "").replace("Watched ", ""),
            channel=item.get("subtitles", [{}])[0].get("name", "Unknown"),
            watched_at=watched_at
        ))
    
    return videos
```

### 4.2 YouTube OAuth (Optional, for Automation)

**When to use:** Users who want daily automated analysis.

**Setup required:**
1. Create Google Cloud project
2. Enable YouTube Data API v3
3. Create OAuth 2.0 credentials
4. Run one-time auth flow to get refresh token

**Scope:** `https://www.googleapis.com/auth/youtube.readonly`

**Implementation:** See Section 9.2 for OAuth setup details.

---

## 5. LLM Backend

### 5.1 Claude Code (Default)

**Why default:** Claude Max subscribers can use this without API costs.

**Requirements:** 
- Claude Code CLI installed (`npm install -g @anthropic-ai/claude-code` or via installer)
- Authenticated (`claude login`)

**Invocation:**
```python
import subprocess
import json

def query_claude_code(prompt: str, use_web_search: bool = False) -> str:
    """Query Claude Code CLI and return response."""
    
    cmd = ["claude", "-p", prompt, "--output-format", "json"]
    
    if not use_web_search:
        cmd.extend(["--allowedTools", ""])  # Disable tools if not needed
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=300  # 5 minute timeout
    )
    
    if result.returncode != 0:
        raise LLMError(f"Claude Code failed: {result.stderr}")
    
    # Parse JSON output
    response = json.loads(result.stdout)
    return response.get("result", "")
```

**Handling web search:**
Claude Code has built-in web search capabilities. For fact-checking, we enable this:
```python
def fact_check_with_web_search(claim: str) -> str:
    prompt = f"""Search the web to verify this claim and report what you find:

Claim: {claim}

Provide:
1. Is this claim accurate, inaccurate, or contested?
2. What sources did you find?
3. Key evidence for or against the claim."""
    
    return query_claude_code(prompt, use_web_search=True)
```

**Rate limiting considerations:**
- Claude Code has usage limits under Max subscription
- Implement delays between calls (e.g., 2 second pause)
- Track usage and warn user if approaching limits

### 5.2 Claude API (Alternative)

**When to use:** Users who prefer API access or need higher throughput.

```python
from anthropic import Anthropic

def query_claude_api(prompt: str, client: Anthropic) -> str:
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text
```

### 5.3 OpenAI API (Alternative)

```python
from openai import OpenAI

def query_openai(prompt: str, client: OpenAI) -> str:
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content
```

### 5.4 Ollama (Alternative, Local)

**When to use:** Privacy-conscious users, offline usage, no API costs.

```python
import requests

def query_ollama(prompt: str, model: str = "llama3.1:70b") -> str:
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": model, "prompt": prompt, "stream": False}
    )
    return response.json()["response"]
```

**Note:** Local models may have lower accuracy for fact-checking tasks.

### 5.5 LLM Backend Abstraction

```python
from abc import ABC, abstractmethod
from enum import Enum

class LLMProvider(Enum):
    CLAUDE_CODE = "claude-code"
    CLAUDE_API = "claude-api"
    OPENAI = "openai"
    OLLAMA = "ollama"

class LLMBackend(ABC):
    @abstractmethod
    def query(self, prompt: str) -> str:
        pass
    
    @abstractmethod
    def query_with_web_search(self, prompt: str) -> str:
        pass

class ClaudeCodeBackend(LLMBackend):
    def query(self, prompt: str) -> str:
        return query_claude_code(prompt, use_web_search=False)
    
    def query_with_web_search(self, prompt: str) -> str:
        return query_claude_code(prompt, use_web_search=True)

def get_backend(provider: LLMProvider, **kwargs) -> LLMBackend:
    if provider == LLMProvider.CLAUDE_CODE:
        return ClaudeCodeBackend()
    elif provider == LLMProvider.CLAUDE_API:
        return ClaudeAPIBackend(api_key=kwargs.get("api_key"))
    # ... etc
```

---

## 6. Content Classification

**Purpose:** Skip entertainment content, only analyze news/commentary.

**Prompt:**
```
Classify this YouTube video as either "ANALYZE" or "SKIP".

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

Respond with ONLY "ANALYZE" or "SKIP" and nothing else.
```

**Implementation:**
```python
def classify_video(video: Video, transcript_preview: str, llm: LLMBackend) -> bool:
    """Returns True if video should be analyzed."""
    prompt = CLASSIFICATION_PROMPT.format(
        title=video.title,
        channel=video.channel,
        transcript_preview=transcript_preview[:1000]  # First ~60 seconds
    )
    
    response = llm.query(prompt).strip().upper()
    return response == "ANALYZE"
```

---

## 7. Transcript Extraction

```python
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

def get_transcript(video_id: str, preferred_languages: list[str] = None) -> tuple[str, str, list]:
    """
    Returns (full_text, language_code, timestamped_segments)
    """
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
        transcript = transcript_list.find_transcript(preferred_languages)
        segments = transcript.fetch()
        full_text = " ".join(seg["text"] for seg in segments)
        return full_text, transcript.language_code, segments
        
    except (TranscriptsDisabled, NoTranscriptFound) as e:
        raise TranscriptError(f"No transcript available: {e}")
```

---

## 8. Analysis Engine

### 8.1 Issue Types (Priority Order)

1. **Factual errors** — Wrong statistics, dates, misattributed quotes
2. **Logical fallacies** — Strawman, false dichotomy, slippery slope, ad hominem
3. **Missing context** — Technically true but misleading framing
4. **Source misrepresentation** — Claims a study/article says X when it doesn't
5. **Unsubstantiated claims** — Stated as fact with no evidence
6. **Missing stance** — One-sided coverage without acknowledging opposing views

### 8.2 Analysis Prompt

```
You are a fact-checker analyzing a YouTube video transcript. Identify misleading information, factual errors, and logical problems.

## Video Information
- Title: {title}
- Channel: {channel}
- Language: {language}

## Transcript (with timestamps)
{transcript_with_timestamps}

## Your Task

Analyze this transcript and identify up to 10 issues. For each issue found:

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
```json
{
  "issues": [
    {
      "timestamp": "MM:SS",
      "claim": "quoted text",
      "issue_type": "type",
      "problem": "explanation",
      "verification_query": "what to search for"
    }
  ],
  "summary": "One paragraph overall assessment"
}
```

If no significant issues found, return: {"issues": [], "summary": "No significant issues identified."}
```

### 8.3 Fact Verification

For each issue, run web search to verify:

```python
def verify_issue(issue: dict, llm: LLMBackend) -> dict:
    """Add verification evidence to an issue."""
    
    verification_prompt = f"""Verify this claim by searching the web:

Claim: {issue['claim']}
Alleged problem: {issue['problem']}
Search focus: {issue['verification_query']}

Search for relevant sources and report:
1. What evidence supports or refutes the claim?
2. What credible sources did you find?
3. Is the claim accurate, inaccurate, misleading, or contested?

Be specific and cite sources."""

    evidence = llm.query_with_web_search(verification_prompt)
    issue["evidence"] = evidence
    return issue
```

### 8.4 Configuration

```python
ANALYSIS_CONFIG = {
    "max_issues_per_video": 10,
    "output_language": "en",  # "en", "zh", or "source"
    "verify_claims": True,     # Enable web search verification
    "llm_delay_seconds": 2,    # Pause between LLM calls
}
```

---

## 9. Cross-Video Aggregation

```
You analyzed {n} videos. Here are the issues found:

{per_video_summaries}

Generate cross-video insights:

1. **Conflicting Claims**: Do any videos make contradictory claims about the same topic?
2. **Channel Summary**: Which channels had the most issues?
3. **Recurring Patterns**: Any misleading narratives appearing in multiple videos?

Return JSON:
```json
{
  "conflicts": [
    {
      "topic": "description",
      "video_a": {"title": "", "claim": ""},
      "video_b": {"title": "", "claim": ""},
      "analysis": "explanation"
    }
  ],
  "channel_summary": [
    {"channel": "", "videos_analyzed": 0, "issues_found": 0, "common_problems": ""}
  ],
  "patterns": [
    {"pattern": "", "videos": [""], "concern": ""}
  ]
}
```
```

---

## 10. Output: HTML Report

### 10.1 Template Structure

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>YouTube Fact-Check Report — {{ date }}</title>
    <style>
        /* Clean, readable styles */
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
               max-width: 900px; margin: 0 auto; padding: 20px; line-height: 1.6; }
        .summary-box { background: #f5f5f5; padding: 20px; border-radius: 8px; margin-bottom: 30px; }
        .video-card { border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin-bottom: 20px; }
        .issue { background: #fff8e1; border-left: 4px solid #ffc107; padding: 15px; margin: 15px 0; }
        .issue.factual-error { border-left-color: #dc3545; background: #ffebee; }
        .issue.logical-fallacy { border-left-color: #9c27b0; background: #f3e5f5; }
        .timestamp { font-family: monospace; background: #eee; padding: 2px 6px; border-radius: 3px; }
        .evidence { background: #e8f5e9; padding: 10px; margin-top: 10px; border-radius: 4px; }
        blockquote { border-left: 3px solid #ccc; margin-left: 0; padding-left: 15px; color: #555; }
    </style>
</head>
<body>
    <h1>📊 YouTube Fact-Check Report</h1>
    <p>Generated: {{ date }} | Videos analyzed: {{ analyzed_count }} | Issues found: {{ total_issues }}</p>
    
    <div class="summary-box">
        <h2>Cross-Video Insights</h2>
        {% if conflicts %}
        <h3>⚠️ Conflicting Claims</h3>
        {% for conflict in conflicts %}
        <p><strong>{{ conflict.topic }}</strong>: "{{ conflict.video_a.title }}" vs "{{ conflict.video_b.title }}"</p>
        <p>{{ conflict.analysis }}</p>
        {% endfor %}
        {% endif %}
        
        {% if patterns %}
        <h3>🔄 Recurring Patterns</h3>
        {% for pattern in patterns %}
        <p><strong>{{ pattern.pattern }}</strong> ({{ pattern.videos|length }} videos): {{ pattern.concern }}</p>
        {% endfor %}
        {% endif %}
    </div>
    
    {% for video in videos %}
    <div class="video-card">
        <h2><a href="https://youtube.com/watch?v={{ video.video_id }}">{{ video.title }}</a></h2>
        <p><strong>Channel:</strong> {{ video.channel }}</p>
        
        {% for issue in video.issues %}
        <div class="issue {{ issue.issue_type|lower|replace(' ', '-') }}">
            <p><span class="timestamp">{{ issue.timestamp }}</span> <strong>{{ issue.issue_type }}</strong></p>
            <blockquote>{{ issue.claim }}</blockquote>
            <p><strong>Problem:</strong> {{ issue.problem }}</p>
            {% if issue.evidence %}
            <div class="evidence">
                <strong>Evidence:</strong> {{ issue.evidence }}
            </div>
            {% endif %}
        </div>
        {% endfor %}
        
        {% if not video.issues %}
        <p>✅ No significant issues identified.</p>
        {% endif %}
    </div>
    {% endfor %}
    
    {% if errors %}
    <div class="summary-box" style="background: #ffebee;">
        <h2>⚠️ Errors</h2>
        {% for error in errors %}
        <p>Could not analyze "{{ error.title }}": {{ error.reason }}</p>
        {% endfor %}
    </div>
    {% endif %}
</body>
</html>
```

### 10.2 Report Generation

```python
from jinja2 import Environment, FileSystemLoader
import webbrowser

def generate_html_report(results: AnalysisResults, output_path: str = "report.html"):
    env = Environment(loader=FileSystemLoader("templates"))
    template = env.get_template("report.html")
    
    html = template.render(
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        analyzed_count=len(results.videos),
        total_issues=sum(len(v.issues) for v in results.videos),
        conflicts=results.aggregation.conflicts,
        patterns=results.aggregation.patterns,
        channel_summary=results.aggregation.channel_summary,
        videos=results.videos,
        errors=results.errors
    )
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    return output_path

def open_report(path: str):
    webbrowser.open(f"file://{os.path.abspath(path)}")
```

---

## 11. Output: Email Digest (Optional)

For users who set up automation.

### 11.1 Configuration

```python
EMAIL_CONFIG = {
    "enabled": False,
    "provider": "sendgrid",  # or "smtp"
    "sendgrid_api_key": "",
    "smtp_host": "",
    "smtp_port": 587,
    "smtp_user": "",
    "smtp_password": "",
    "from_address": "factchecker@yourdomain.com",
    "to_address": "you@example.com",
}
```

### 11.2 SendGrid Implementation

```python
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, HtmlContent

def send_email_digest(results: AnalysisResults, config: dict):
    if not config.get("enabled"):
        return
    
    html_content = generate_email_html(results)
    
    message = Mail(
        from_email=config["from_address"],
        to_emails=config["to_address"],
        subject=f"YouTube Fact-Check Digest — {datetime.now().strftime('%Y-%m-%d')}",
        html_content=HtmlContent(html_content)
    )
    
    client = SendGridAPIClient(config["sendgrid_api_key"])
    client.send(message)
```

---

## 12. CLI Interface

```python
import click

@click.group()
def cli():
    """YouTube Fact-Checker: Analyze your watch history for misinformation."""
    pass

@cli.command()
@click.option("--takeout", type=click.Path(exists=True), help="Path to Google Takeout watch-history.json")
@click.option("--oauth", is_flag=True, help="Use YouTube OAuth (requires setup)")
@click.option("--days", default=7, help="Days of history to analyze (default: 7)")
@click.option("--llm", type=click.Choice(["claude-code", "claude-api", "openai", "ollama"]), 
              default="claude-code", help="LLM backend to use")
@click.option("--output", type=click.Choice(["html", "email", "both"]), default="html")
@click.option("--output-path", default="report.html", help="Output file path for HTML report")
@click.option("--language", default="en", help="Output language: en, zh, or source")
@click.option("--open/--no-open", default=True, help="Open HTML report in browser")
def analyze(takeout, oauth, days, llm, output, output_path, language, open):
    """Analyze YouTube watch history for misinformation."""
    
    # Validate input source
    if not takeout and not oauth:
        raise click.UsageError("Must specify either --takeout or --oauth")
    
    click.echo(f"🎬 YouTube Fact-Checker")
    click.echo(f"   LLM Backend: {llm}")
    click.echo(f"   Analyzing last {days} days")
    click.echo()
    
    # Load videos
    if takeout:
        click.echo(f"📂 Loading from Takeout: {takeout}")
        videos = parse_takeout(takeout, days_back=days)
    else:
        click.echo("🔐 Fetching via YouTube OAuth...")
        videos = fetch_oauth_history(days_back=days)
    
    click.echo(f"   Found {len(videos)} videos")
    
    # Initialize LLM
    backend = get_backend(LLMProvider(llm))
    
    # Process videos
    results = process_videos(videos, backend, language=language)
    
    # Generate output
    if output in ("html", "both"):
        report_path = generate_html_report(results, output_path)
        click.echo(f"📄 Report saved: {report_path}")
        if open:
            open_report(report_path)
    
    if output in ("email", "both"):
        send_email_digest(results, load_email_config())
        click.echo("📧 Email sent")
    
    click.echo()
    click.echo(f"✅ Done! Analyzed {len(results.videos)} videos, found {sum(len(v.issues) for v in results.videos)} issues.")

@cli.command()
def setup_oauth():
    """Set up YouTube OAuth credentials for automated analysis."""
    click.echo("YouTube OAuth Setup")
    click.echo("=" * 40)
    click.echo()
    click.echo("1. Go to console.cloud.google.com")
    click.echo("2. Create a new project (or select existing)")
    click.echo("3. Enable 'YouTube Data API v3'")
    click.echo("4. Create OAuth 2.0 credentials (Desktop app)")
    click.echo("5. Download the JSON and save as 'client_secrets.json'")
    click.echo()
    
    if not os.path.exists("client_secrets.json"):
        click.echo("❌ client_secrets.json not found. Please download it first.")
        return
    
    click.echo("Starting OAuth flow...")
    credentials = run_oauth_flow()
    
    # Save refresh token
    with open(".youtube_token", "w") as f:
        f.write(credentials.refresh_token)
    
    click.echo("✅ OAuth setup complete! Token saved to .youtube_token")

if __name__ == "__main__":
    cli()
```

---

## 13. Configuration File

Users can create `config.yaml` for persistent settings:

```yaml
# config.yaml

# LLM Backend
llm:
  provider: claude-code  # claude-code, claude-api, openai, ollama
  # api_key: sk-...  # Only needed for API providers
  # ollama_model: llama3.1:70b  # Only for Ollama

# Analysis settings
analysis:
  max_issues_per_video: 10
  output_language: en  # en, zh, source
  verify_claims: true
  days_back: 7

# Output settings
output:
  format: html  # html, email, both
  html_path: report.html
  open_browser: true

# Email (optional, for automation)
email:
  enabled: false
  provider: sendgrid  # sendgrid, smtp
  sendgrid_api_key: ""
  from_address: ""
  to_address: ""
```

---

## 14. Project Structure

```
youtube-factchecker/
├── src/
│   └── ytfactcheck/
│       ├── __init__.py
│       ├── __main__.py          # CLI entry point
│       ├── cli.py               # Click CLI commands
│       ├── config.py            # Configuration loading
│       ├── models.py            # Data classes (Video, Issue, etc.)
│       ├── input/
│       │   ├── __init__.py
│       │   ├── takeout.py       # Google Takeout parser
│       │   └── oauth.py         # YouTube OAuth client
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── base.py          # LLMBackend ABC
│       │   ├── claude_code.py   # Claude Code backend
│       │   ├── claude_api.py    # Claude API backend
│       │   ├── openai.py        # OpenAI backend
│       │   └── ollama.py        # Ollama backend
│       ├── analysis/
│       │   ├── __init__.py
│       │   ├── classifier.py    # Content classification
│       │   ├── transcript.py    # Transcript extraction
│       │   ├── analyzer.py      # Issue detection
│       │   └── aggregator.py    # Cross-video insights
│       └── output/
│           ├── __init__.py
│           ├── html.py          # HTML report generation
│           └── email.py         # Email sending
├── templates/
│   ├── report.html              # HTML report template
│   └── email.html               # Email template
├── tests/
│   ├── test_takeout.py
│   ├── test_classifier.py
│   ├── test_analyzer.py
│   └── fixtures/
│       └── sample_takeout.json
├── config.example.yaml
├── requirements.txt
├── setup.py
├── LICENSE
└── README.md
```

---

## 15. Dependencies

```
# requirements.txt

# Core
click>=8.0.0
pyyaml>=6.0
jinja2>=3.0.0

# YouTube
youtube-transcript-api>=0.6.0
google-api-python-client>=2.0.0
google-auth-oauthlib>=1.0.0

# LLM Providers (optional, based on chosen backend)
anthropic>=0.18.0  # For Claude API
openai>=1.0.0      # For OpenAI
requests>=2.28.0   # For Ollama

# Email (optional)
sendgrid>=6.10.0

# Dev
pytest>=7.0.0
```

---

## 16. Error Handling

| Error | Behavior |
|-------|----------|
| Takeout file not found | Exit with clear error message |
| Invalid Takeout format | Exit with format guidance |
| Claude Code not installed | Suggest installation command |
| Claude Code rate limited | Pause and retry with backoff |
| Transcript unavailable | Log in errors section, continue |
| LLM timeout | Retry once, then skip video |
| Network error | Retry with backoff |

---

## 17. Implementation Checklist

- [ ] Set up project structure
- [ ] Implement Google Takeout parser
- [ ] Implement Claude Code backend
- [ ] Implement content classifier
- [ ] Implement transcript extraction
- [ ] Implement analysis engine
- [ ] Implement cross-video aggregation
- [ ] Create HTML report template
- [ ] Build CLI with Click
- [ ] Add YouTube OAuth support (optional flow)
- [ ] Add email output (optional)
- [ ] Add alternative LLM backends
- [ ] Write README with quick start guide
- [ ] Add sample Takeout fixture for testing
- [ ] Test end-to-end flow
