from abc import ABC, abstractmethod
from enum import Enum


class LLMProvider(Enum):
    CLAUDE_CODE = "claude-code"
    CLAUDE_API = "claude-api"
    OPENAI = "openai"
    OLLAMA = "ollama"


class LLMError(Exception):
    pass


class LLMBackend(ABC):
    @abstractmethod
    def query(self, prompt: str) -> str:
        pass

    @abstractmethod
    def query_with_web_search(self, prompt: str) -> str:
        pass


def get_backend(provider: LLMProvider, **kwargs) -> LLMBackend:
    if provider == LLMProvider.CLAUDE_CODE:
        from ytfactcheck.llm.claude_code import ClaudeCodeBackend
        return ClaudeCodeBackend()
    elif provider == LLMProvider.CLAUDE_API:
        from ytfactcheck.llm.claude_api import ClaudeAPIBackend
        return ClaudeAPIBackend(api_key=kwargs.get("api_key"))
    elif provider == LLMProvider.OPENAI:
        from ytfactcheck.llm.openai_backend import OpenAIBackend
        return OpenAIBackend(api_key=kwargs.get("api_key"))
    elif provider == LLMProvider.OLLAMA:
        from ytfactcheck.llm.ollama import OllamaBackend
        return OllamaBackend(model=kwargs.get("model", "llama3.1:70b"))
    else:
        raise ValueError(f"Unknown provider: {provider}")
