import os

from ytfactcheck.llm.base import LLMBackend, LLMError


class OpenAIBackend(LLMBackend):
    def __init__(self, api_key: str | None = None):
        try:
            from openai import OpenAI
        except ImportError:
            raise LLMError("Install openai: pip install openai")

        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise LLMError("Set OPENAI_API_KEY environment variable")
        self.client = OpenAI(api_key=key)

    def query(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

    def query_with_web_search(self, prompt: str) -> str:
        return self.query(prompt)
