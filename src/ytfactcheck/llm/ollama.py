import requests

from ytfactcheck.llm.base import LLMBackend, LLMError


class OllamaBackend(LLMBackend):
    def __init__(self, model: str = "llama3.1:70b"):
        self.model = model
        self.base_url = "http://localhost:11434"

    def query(self, prompt: str) -> str:
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=300,
            )
            response.raise_for_status()
            return response.json()["response"]
        except requests.ConnectionError:
            raise LLMError(
                "Cannot connect to Ollama. Is it running? Start with: ollama serve"
            )
        except requests.Timeout:
            raise LLMError("Ollama request timed out")

    def query_with_web_search(self, prompt: str) -> str:
        # Ollama doesn't support web search
        return self.query(prompt)
