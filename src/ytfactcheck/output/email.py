from datetime import datetime

from ytfactcheck.models import AnalysisResults


def generate_email_html(results: AnalysisResults) -> str:
    parts = [f"<h1>YouTube Fact-Check Digest — {datetime.now().strftime('%Y-%m-%d')}</h1>"]
    parts.append(f"<p>Videos analyzed: {len(results.videos)} | "
                 f"Issues found: {sum(len(v.issues) for v in results.videos)}</p>")

    for video in results.videos:
        parts.append(f"<h2>{video.title} ({video.channel})</h2>")
        if video.issues:
            for issue in video.issues:
                parts.append(
                    f"<p><b>[{issue.timestamp}] {issue.issue_type}</b>: "
                    f"{issue.problem}</p>"
                )
        else:
            parts.append("<p>No significant issues identified.</p>")

    return "\n".join(parts)


def send_email_digest(results: AnalysisResults, config: dict):
    if not config.get("enabled"):
        return

    html_content = generate_email_html(results)

    provider = config.get("provider", "sendgrid")

    if provider == "sendgrid":
        _send_sendgrid(html_content, config)
    elif provider == "smtp":
        _send_smtp(html_content, config)


def _send_sendgrid(html_content: str, config: dict):
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import HtmlContent, Mail

    message = Mail(
        from_email=config["from_address"],
        to_emails=config["to_address"],
        subject=f"YouTube Fact-Check Digest — {datetime.now().strftime('%Y-%m-%d')}",
        html_content=HtmlContent(html_content),
    )
    client = SendGridAPIClient(config["sendgrid_api_key"])
    client.send(message)


def _send_smtp(html_content: str, config: dict):
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"YouTube Fact-Check Digest — {datetime.now().strftime('%Y-%m-%d')}"
    msg["From"] = config["from_address"]
    msg["To"] = config["to_address"]
    msg.attach(MIMEText(html_content, "html"))

    with smtplib.SMTP(config["smtp_host"], config["smtp_port"]) as server:
        server.starttls()
        server.login(config["smtp_user"], config["smtp_password"])
        server.send_message(msg)
