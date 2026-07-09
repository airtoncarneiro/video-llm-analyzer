from __future__ import annotations

import base64
import json
import mimetypes
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LLMConfig:
    enabled: bool = True
    api_url: str = "http://localhost:1234/api/v1/chat"
    model: str = "qwen/qwen3-vl-8b"
    prompt_file: Path = Path("prompts/prompt.md")
    output_file: Path = Path("output/analysis.json")
    synthesis_prompt_file: Path = Path("prompts/synthesis_prompt.md")
    synthesized_output_file: Path = Path("output/analysis_synthesized.json")
    log_level: str = "INFO"
    log_file: Path = Path("output/app.log")
    system_prompt: str = "Responda somente com JSON valido."
    timeout_seconds: int = 300


class LLMClient:
    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def analyze_images(self, image_paths: list[Path], prompt: str) -> Any:
        ordered_image_paths = sorted(image_paths, key=lambda path: path.name)
        prompt_with_image_names = "\n\nImagens enviadas em ordem:\n" + "\n".join(
            f"- {path.name}" for path in ordered_image_paths
        )
        payload = {
            "model": self.config.model,
            "system_prompt": self.config.system_prompt,
            "input": [
                {"type": "text", "content": prompt + prompt_with_image_names},
                *[_encode_image(path) for path in ordered_image_paths],
            ],
        }

        request = urllib.request.Request(
            self.config.api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Falha ao chamar a API LLM: HTTP {exc.code} - {error_body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Falha ao chamar a API LLM: {exc}") from exc

        return parse_llm_json_response(json.loads(body))

    def synthesize_json(self, payload: Any, prompt: str) -> Any:
        request_payload = {
            "model": self.config.model,
            "system_prompt": self.config.system_prompt,
            "input": [
                {"type": "text", "content": prompt + "\n\nJSON para sintetizar:\n" + json.dumps(payload, ensure_ascii=False, indent=2)},
            ],
        }

        request = urllib.request.Request(
            self.config.api_url,
            data=json.dumps(request_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Falha ao chamar a API LLM: HTTP {exc.code} - {error_body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Falha ao chamar a API LLM: {exc}") from exc

        return parse_llm_json_response(json.loads(body))


def load_prompt(prompt_file: Path) -> str:
    return prompt_file.read_text(encoding="utf-8")


def save_aggregated_json(output_file: Path, payload: Any) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def parse_llm_json_response(response: dict[str, Any]) -> Any:
    content = _extract_response_content(response)

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return json.loads(_extract_json_fragment(content))


def _extract_response_content(response: dict[str, Any]) -> str:
    if "output" in response:
        output = response["output"]
        if isinstance(output, list) and output:
            first_output = output[0]
            if isinstance(first_output, dict) and "content" in first_output:
                return str(first_output["content"])
        if isinstance(output, str):
            return output

    choices = response.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message", {})
        content = message.get("content")
        if isinstance(content, str):
            return content

    raise ValueError("Resposta do LLM nao contem um campo de conteudo reconhecido.")


def _extract_json_fragment(content: str) -> str:
    start_positions = [position for position in (content.find("["), content.find("{")) if position >= 0]
    if not start_positions:
        raise ValueError("Resposta do LLM nao contem JSON.")

    start = min(start_positions)
    end = max(content.rfind("]"), content.rfind("}"))
    if end < start:
        raise ValueError("Resposta do LLM contem JSON incompleto.")

    return content[start : end + 1]


def _encode_image(path: Path) -> dict[str, str]:
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")

    return {
        "type": "image",
        "data_url": f"data:{mime_type};base64,{encoded}",
    }
