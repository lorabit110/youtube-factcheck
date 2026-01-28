import os
import time

import click

from ytfactcheck.analysis.aggregator import aggregate_results
from ytfactcheck.analysis.analyzer import analyze_video
from ytfactcheck.analysis.classifier import classify_video
from ytfactcheck.analysis.transcript import TranscriptError, get_transcript
from ytfactcheck.config import load_config
from ytfactcheck.input.takeout import parse_takeout
from ytfactcheck.llm.base import LLMError, LLMProvider, get_backend
from ytfactcheck.models import AnalysisError, AnalysisResults
from ytfactcheck.output.html import generate_html_report, open_report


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
@click.option("--output", "output_fmt", type=click.Choice(["html", "email", "both"]), default="html")
@click.option("--output-path", default="report.html", help="Output file path for HTML report")
@click.option("--language", default="en", help="Output language: en, zh, or source")
@click.option("--open/--no-open", "open_browser", default=True, help="Open HTML report in browser")
@click.option("--no-verify", is_flag=True, help="Skip web search verification of claims")
def analyze(takeout, oauth, days, llm, output_fmt, output_path, language, open_browser, no_verify):
    """Analyze YouTube watch history for misinformation."""
    if not takeout and not oauth:
        raise click.UsageError("Must specify either --takeout or --oauth")

    config = load_config()

    click.echo("YouTube Fact-Checker")
    click.echo(f"  LLM Backend: {llm}")
    click.echo(f"  Analyzing last {days} days")
    click.echo()

    # Load videos
    if takeout:
        click.echo(f"Loading from Takeout: {takeout}")
        videos = parse_takeout(takeout, days_back=days)
    else:
        click.echo("Fetching via YouTube OAuth...")
        from ytfactcheck.input.oauth import fetch_oauth_history
        videos = fetch_oauth_history(days_back=days)

    click.echo(f"  Found {len(videos)} videos")
    if not videos:
        click.echo("No videos found in the specified time range.")
        return

    # Initialize LLM
    try:
        backend = get_backend(LLMProvider(llm))
    except LLMError as e:
        click.echo(f"Error: {e}", err=True)
        return

    delay = config["analysis"]["llm_delay_seconds"]
    verify = not no_verify and config["analysis"]["verify_claims"]
    max_issues = config["analysis"]["max_issues_per_video"]

    results = AnalysisResults()

    for i, video in enumerate(videos, 1):
        click.echo(f"\n[{i}/{len(videos)}] {video.title}")

        # Get transcript
        try:
            full_text, lang, segments = get_transcript(video.video_id)
            video.transcript = full_text
            video.language = lang
            video.segments = segments
        except TranscriptError as e:
            click.echo(f"  Skipped (no transcript): {e}")
            results.errors.append(AnalysisError(title=video.title, reason=str(e)))
            continue

        # Classify
        click.echo("  Classifying...")
        time.sleep(delay)
        try:
            should_analyze = classify_video(video, full_text[:1000], backend)
        except LLMError as e:
            click.echo(f"  Classification failed: {e}")
            results.errors.append(AnalysisError(title=video.title, reason=f"Classification failed: {e}"))
            continue

        if not should_analyze:
            click.echo("  Skipped (entertainment content)")
            continue

        # Analyze
        click.echo("  Analyzing...")
        time.sleep(delay)
        try:
            video_result = analyze_video(
                video, backend, max_issues=max_issues,
                verify_claims=verify, delay_seconds=delay,
            )
            results.videos.append(video_result)
            click.echo(f"  Found {len(video_result.issues)} issue(s)")
        except LLMError as e:
            click.echo(f"  Analysis failed: {e}")
            results.errors.append(AnalysisError(title=video.title, reason=f"Analysis failed: {e}"))

    # Aggregate
    if results.videos:
        click.echo("\nGenerating cross-video insights...")
        time.sleep(delay)
        try:
            results.aggregation = aggregate_results(results.videos, backend)
        except LLMError:
            click.echo("  Aggregation failed, skipping.")

    # Output
    if output_fmt in ("html", "both"):
        report_path = generate_html_report(results, output_path)
        click.echo(f"\nReport saved: {report_path}")
        if open_browser:
            open_report(report_path)

    if output_fmt in ("email", "both"):
        from ytfactcheck.output.email import send_email_digest
        email_config = config.get("email", {})
        try:
            send_email_digest(results, email_config)
            click.echo("Email sent")
        except Exception as e:
            click.echo(f"Email failed: {e}", err=True)

    total_issues = sum(len(v.issues) for v in results.videos)
    click.echo(f"\nDone! Analyzed {len(results.videos)} videos, found {total_issues} issues.")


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
        click.echo("client_secrets.json not found. Please download it first.")
        return

    from ytfactcheck.input.oauth import run_oauth_flow
    click.echo("Starting OAuth flow...")
    credentials = run_oauth_flow()

    with open(".youtube_token", "w") as f:
        f.write(credentials.refresh_token)

    click.echo("OAuth setup complete! Token saved to .youtube_token")


if __name__ == "__main__":
    cli()
