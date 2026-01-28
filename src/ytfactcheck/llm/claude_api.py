import os

from ytfactcheck.llm.base import LLMBackend, LLMError


class ClaudeAPIBackend(LLMBackend):
    def __init__(self, api_key: str | None = None):
        try:
            from anthropic import Anthropic
        except ImportError:
            raise LLMError("Install anthropic: pip install anthropic")

        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise LLMError("Set ANTHROPIC_API_KEY environment variable")
        self.client = Anthropic(api_key=key)

    def query(self, prompt: str) -> str:
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text

    def query_with_web_search(self, prompt: str) -> str:
        # Claude API doesn't have built-in web search; fall back to regular query
        return self.query(prompt)
