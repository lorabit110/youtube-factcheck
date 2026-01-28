import os
import yaml


DEFAULT_CONFIG = {
    "llm": {
        "provider": "claude-code",
    },
    "analysis": {
        "max_issues_per_video": 10,
        "output_language": "en",
        "verify_claims": True,
        "days_back": 7,
        "llm_delay_seconds": 2,
    },
    "output": {
        "format": "html",
        "html_path": "report.html",
        "open_browser": True,
    },
    "email": {
        "enabled": False,
        "provider": "sendgrid",
        "sendgrid_api_key": "",
        "smtp_host": "",
        "smtp_port": 587,
        "smtp_user": "",
        "smtp_password": "",
        "from_address": "",
        "to_address": "",
    },
}


def load_config(config_path: str = "config.yaml") -> dict:
    config = dict(DEFAULT_CONFIG)
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            user_config = yaml.safe_load(f) or {}
        _deep_merge(config, user_config)
    return config


def _deep_merge(base: dict, override: dict):
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
