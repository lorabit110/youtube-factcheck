import os
import webbrowser
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ytfactcheck.models import AnalysisResults


def _get_template_dir() -> str:
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "templates")


def generate_html_report(
    results: AnalysisResults, output_path: str = "report.html"
) -> str:
    template_dir = _get_template_dir()
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("report.html")

    html = template.render(
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        analyzed_count=len(results.videos),
        total_issues=sum(len(v.issues) for v in results.videos),
        conflicts=results.aggregation.conflicts,
        patterns=results.aggregation.patterns,
        channel_summary=results.aggregation.channel_summary,
        videos=results.videos,
        errors=results.errors,
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path


def open_report(path: str):
    webbrowser.open(f"file://{os.path.abspath(path)}")
