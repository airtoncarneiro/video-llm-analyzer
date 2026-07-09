from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from video_llm_analyzer.extractor import (
    ExtractionConfig,
    clear_frames_dir,
    discover_videos,
    extract_changed_frames_from_video,
)
from video_llm_analyzer.llm import LLMClient, LLMConfig, load_prompt, save_aggregated_json

SYNTHESIS_PROMPT = """Você é um assistente de ETL. Receberá um JSON com análises de frames de vídeos. Retorne APENAS um JSON sintetizado por vídeo, sem texto adicional, seguindo estritamente estas regras:

1. \"get-date\": Retorne a data e hora completas (extraída do primeiro frame que contenha a data completa).
2. \"terminal_aberto\": Avalie a sequência de frames. Se todos forem true, retorne true. Se os últimos frames mudaram para false, retorne false (o estado final prevalece).
3. \"total_frames\" e \"frames_enviados_llm\": Copie os valores exatos do objeto raiz do vídeo.

Formato de saída obrigatório:
{
  \"nome_do_video.mp4\": {
    \"get-date\": \"data e hora completas\",
    \"terminal_aberto\": true/false,
    \"total_frames\": 0,
    \"frames_enviados_llm\": 0
  }
}
"""


@dataclass(frozen=True)
class ProcessingResult:
    videos_processed: int
    frames_read: int
    frames_saved: int
    llm_requests: int
    output_file: Path | None


def process_videos(extraction_config: ExtractionConfig, llm_config: LLMConfig) -> ProcessingResult:
    extraction_config.frames_dir.mkdir(parents=True, exist_ok=True)

    if not extraction_config.debug:
        clear_frames_dir(extraction_config.frames_dir)

    prompt = load_prompt(llm_config.prompt_file) if llm_config.enabled else ""
    llm_client = LLMClient(llm_config) if llm_config.enabled else None
    video_results: list[dict[str, Any]] = []

    videos_processed = 0
    frames_read = 0
    frames_saved = 0
    llm_requests = 0

    for video_path in discover_videos(extraction_config.video_dir):
        try:
            extraction_result = extract_changed_frames_from_video(video_path, extraction_config)
            videos_processed += 1
            frames_read += extraction_result.frames_read
            frames_saved += extraction_result.frames_saved

            if llm_client is not None:
                per_frame_analysis: list[dict[str, Any]] = []
                for frame_path in extraction_result.saved_frame_paths:
                    analysis = normalize_video_analysis(
                        llm_client.analyze_images([frame_path], prompt)
                    )
                    llm_requests += 1
                    per_frame_analysis.append(
                        {
                            "frame": frame_path.name,
                            "analysis": analysis,
                        }
                    )

                video_results.append(
                    {
                        "video": video_path.name,
                        "total_frames": extraction_result.frames_read,
                        "frames_enviados_llm": extraction_result.frames_saved,
                        "analysis": per_frame_analysis,
                    }
                )
        finally:
            if not extraction_config.debug:
                clear_frames_dir(extraction_config.frames_dir)

    output_file = None
    if llm_config.enabled:
        output_file = llm_config.output_file
        save_aggregated_json(output_file, {"videos": video_results})

        if llm_client is not None:
            synthesis_payload = _build_synthesis_payload(video_results)
            synthesized_json = llm_client.synthesize_json(synthesis_payload, SYNTHESIS_PROMPT)
            synthesized_output_file = output_file.with_name("analysis_synthesized.json")
            save_aggregated_json(synthesized_output_file, synthesized_json)

    return ProcessingResult(
        videos_processed=videos_processed,
        frames_read=frames_read,
        frames_saved=frames_saved,
        llm_requests=llm_requests,
        output_file=output_file,
    )


def normalize_video_analysis(raw_analysis: Any) -> dict[str, Any]:
    if isinstance(raw_analysis, dict):
        nested_analysis = raw_analysis.get("analysis")
        if isinstance(nested_analysis, (dict, list)):
            return normalize_video_analysis(nested_analysis)

        return {
            "get-date": raw_analysis.get("get-date", ""),
            "terminal_aberto": _normalize_bool(raw_analysis.get("terminal_aberto", False)),
        }

    if isinstance(raw_analysis, list):
        if not raw_analysis:
            return {"get-date": "", "terminal_aberto": False}

        date_value = ""
        terminal_aberto = False
        for item in raw_analysis:
            if not isinstance(item, dict):
                continue
            if not date_value and item.get("get-date"):
                date_value = item["get-date"]
            if "terminal_aberto" in item:
                terminal_aberto = _normalize_bool(item["terminal_aberto"])

        return {"get-date": date_value, "terminal_aberto": terminal_aberto}

    raise ValueError("Analise do LLM deve ser um objeto JSON ou uma lista de objetos JSON.")


def _normalize_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "y", "sim"}
    return bool(value)


def _build_synthesis_payload(video_results: list[dict[str, Any]]) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    for video_result in video_results:
        payload[video_result["video"]] = {
            "total_frames": video_result["total_frames"],
            "frames_enviados_llm": video_result["frames_enviados_llm"],
            "analysis": video_result["analysis"],
        }
    return payload
