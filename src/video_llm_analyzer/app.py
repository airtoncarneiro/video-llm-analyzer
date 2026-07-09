from __future__ import annotations

import logging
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

logger = logging.getLogger("video_llm_analyzer")


class ColoredFormatter(logging.Formatter):
    COLORS = {
        logging.DEBUG: "\033[90m",
        logging.INFO: "\033[94m",
        logging.WARNING: "\033[93m",
        logging.ERROR: "\033[91m",
        logging.CRITICAL: "\033[95m",
    }
    RESET = "\033[0m"
    SPECIAL_COLORS = {
        "processando video": "\033[96m",
        "videos encontrados": "\033[96m",
        "iniciando processamento": "\033[92m",
        "enviando frame ao llm": "\033[95m",
        "gerando json sintetizado": "\033[92m",
        "salvando json": "\033[92m",
        "config:": "\033[90m",
    }

    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        color = self._get_message_color(message)
        if color is None:
            color = self.COLORS.get(record.levelno, self.RESET)

        record.levelname = f"{color}{record.levelname}{self.RESET}"
        try:
            formatted = super().format(record)
        finally:
            record.levelname = record.levelname.replace(color, "", 1).replace(self.RESET, "", 1)

        if color != self.RESET and color != self.COLORS.get(record.levelno, self.RESET):
            return formatted.replace(message, f"{color}{message}{self.RESET}", 1)

        return formatted

    def _get_message_color(self, message: str) -> str | None:
        normalized = message.lower()
        for token, color in self.SPECIAL_COLORS.items():
            if token in normalized:
                return color
        return None


def configure_logging(llm_config: LLMConfig) -> None:
    log_level = getattr(logging, str(llm_config.log_level).upper(), logging.INFO)
    log_file = llm_config.log_file
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger.setLevel(log_level)
    logger.handlers.clear()

    plain_formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    color_formatter = ColoredFormatter("%(asctime)s - %(levelname)s - %(message)s")

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(color_formatter)
    logger.addHandler(stream_handler)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(plain_formatter)
    logger.addHandler(file_handler)


@dataclass(frozen=True)
class ProcessingResult:
    videos_processed: int
    frames_read: int
    frames_saved: int
    llm_requests: int
    output_file: Path | None


def process_videos(extraction_config: ExtractionConfig, llm_config: LLMConfig) -> ProcessingResult:
    configure_logging(llm_config)
    extraction_config.frames_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Iniciando processamento ==========")
    logger.info(
        "Config: video_dir=%s frames_dir=%s debug=%s llm_enabled=%s",
        extraction_config.video_dir,
        extraction_config.frames_dir,
        extraction_config.debug,
        llm_config.enabled,
    )

    if not extraction_config.debug:
        logger.info("Limpando diretorio de frames")
        clear_frames_dir(extraction_config.frames_dir)

    prompt = load_prompt(llm_config.prompt_file) if llm_config.enabled else ""
    synthesis_prompt = (
        load_prompt(llm_config.synthesis_prompt_file) if llm_config.enabled else ""
    )
    llm_client = LLMClient(llm_config) if llm_config.enabled else None
    video_results: list[dict[str, Any]] = []

    videos_processed = 0
    frames_read = 0
    frames_saved = 0
    llm_requests = 0

    discovered_videos = discover_videos(extraction_config.video_dir)
    logger.info("Videos encontrados: %d", len(discovered_videos))

    for video_path in discovered_videos:
        logger.info("Processando video: %s", video_path.name)
        try:
            extraction_result = extract_changed_frames_from_video(video_path, extraction_config)
            videos_processed += 1
            frames_read += extraction_result.frames_read
            frames_saved += extraction_result.frames_saved
            logger.info(
                "Frames lidos para %s: %d | frames salvos: %d",
                video_path.name,
                extraction_result.frames_read,
                extraction_result.frames_saved,
            )

            if llm_client is not None:
                per_frame_analysis: list[dict[str, Any]] = []
                for frame_path in extraction_result.saved_frame_paths:
                    logger.info("Enviando frame ao LLM: %s", frame_path.name)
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
        logger.info("Salvando JSON detalhado em %s", output_file)
        save_aggregated_json(output_file, {"videos": video_results})

        if llm_client is not None:
            logger.info("Gerando JSON sintetizado")
            synthesis_payload = _build_synthesis_payload(video_results)
            synthesized_json = llm_client.synthesize_json(synthesis_payload, synthesis_prompt)
            synthesized_output_file = llm_config.synthesized_output_file
            logger.info("Salvando JSON sintetizado em %s", synthesized_output_file)
            save_aggregated_json(synthesized_output_file, synthesized_json)

    logger.info("Processamento concluido ==========")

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
