import json
import subprocess

from ytfactcheck.llm.base import LLMBackend, LLMError


class ClaudeCodeBackend(LLMBackend):
    def query(self, prompt: str) -> str:
        return self._run(prompt, use_web_search=False)

    def query_with_web_search(self, prompt: str) -> str:
        return self._run(prompt, use_web_search=True)

    def _run(self, prompt: str, use_web_search: bool = False) -> str:
        cmd = ["claude", "-p", prompt, "--output-format", "json"]

        if not use_web_search:
            cmd.extend(["--allowedTools", ""])

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )
        except FileNotFoundError:
            raise LLMError(
                "Claude Code CLI not found. Install with: "
                "npm install -g @anthropic-ai/claude-code"
            )
        except subprocess.TimeoutExpired:
            raise LLMError("Claude Code timed out after 300 seconds")

        if result.returncode != 0:
            raise LLMError(f"Claude Code failed: {result.stderr}")

        try:
            response = json.loads(result.stdout)
            return response.get("result", "")
        except json.JSONDecodeError:
            return result.stdout.strip()
