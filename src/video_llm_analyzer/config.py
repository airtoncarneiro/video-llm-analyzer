from __future__ import annotations

import configparser
from pathlib import Path

from video_llm_analyzer.extractor import ExtractionConfig
from video_llm_analyzer.llm import LLMConfig


DEFAULT_CONFIG_PATH = Path("config.ini")
EXTRACTION_SECTION = "extraction"
LLM_SECTION = "llm"


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> ExtractionConfig:
    parser = configparser.ConfigParser()

    if config_path.exists():
        parser.read(config_path)

    section = parser[EXTRACTION_SECTION] if parser.has_section(EXTRACTION_SECTION) else {}

    return ExtractionConfig(
        video_dir=Path(section.get("video_dir", str(ExtractionConfig.video_dir))),
        frames_dir=Path(section.get("frames_dir", str(ExtractionConfig.frames_dir))),
        min_change_ratio=float(section.get("min_change_ratio", ExtractionConfig.min_change_ratio)),
        pixel_threshold=int(section.get("pixel_threshold", ExtractionConfig.pixel_threshold)),
        image_ext=section.get("image_ext", ExtractionConfig.image_ext),
        save_first_frame=_parse_bool(section.get("save_first_frame", ExtractionConfig.save_first_frame)),
        debug=_parse_bool(section.get("debug", ExtractionConfig.debug)),
    )


def load_llm_config(config_path: Path = DEFAULT_CONFIG_PATH) -> LLMConfig:
    parser = configparser.ConfigParser()

    if config_path.exists():
        parser.read(config_path)

    section = parser[LLM_SECTION] if parser.has_section(LLM_SECTION) else {}

    return LLMConfig(
        enabled=_parse_bool(section.get("enabled", LLMConfig.enabled)),
        api_url=section.get("api_url", LLMConfig.api_url),
        model=section.get("model", LLMConfig.model),
        prompt_file=Path(section.get("prompt_file", str(LLMConfig.prompt_file))),
        output_file=Path(section.get("output_file", str(LLMConfig.output_file))),
        synthesis_prompt_file=Path(
            section.get("synthesis_prompt_file", str(LLMConfig.synthesis_prompt_file))
        ),
        synthesized_output_file=Path(
            section.get("synthesized_output_file", str(LLMConfig.synthesized_output_file))
        ),
        log_level=section.get("log_level", LLMConfig.log_level),
        log_file=Path(section.get("log_file", str(LLMConfig.log_file))),
        system_prompt=section.get("system_prompt", LLMConfig.system_prompt),
        timeout_seconds=int(section.get("timeout_seconds", LLMConfig.timeout_seconds)),
    )


def merge_cli_args(base_config: ExtractionConfig, args: object) -> ExtractionConfig:
    return ExtractionConfig(
        video_dir=args.video_dir or base_config.video_dir,
        frames_dir=args.frames_dir or base_config.frames_dir,
        min_change_ratio=(
            args.min_change_ratio
            if args.min_change_ratio is not None
            else base_config.min_change_ratio
        ),
        pixel_threshold=(
            args.pixel_threshold if args.pixel_threshold is not None else base_config.pixel_threshold
        ),
        image_ext=args.image_ext or base_config.image_ext,
        save_first_frame=(
            not args.skip_first_frame
            if args.skip_first_frame is not None
            else base_config.save_first_frame
        ),
        debug=args.debug if args.debug is not None else base_config.debug,
    )


def merge_llm_cli_args(base_config: LLMConfig, args: object) -> LLMConfig:
    return LLMConfig(
        enabled=args.llm_enabled if args.llm_enabled is not None else base_config.enabled,
        api_url=args.llm_api_url or base_config.api_url,
        model=args.llm_model or base_config.model,
        prompt_file=args.prompt_file or base_config.prompt_file,
        output_file=args.output_file or base_config.output_file,
        synthesis_prompt_file=base_config.synthesis_prompt_file,
        synthesized_output_file=base_config.synthesized_output_file,
        log_level=base_config.log_level,
        log_file=base_config.log_file,
        system_prompt=args.system_prompt or base_config.system_prompt,
        timeout_seconds=(
            args.llm_timeout_seconds
            if args.llm_timeout_seconds is not None
            else base_config.timeout_seconds
        ),
    )


def _parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value

    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False

    raise ValueError(f"Valor booleano invalido no arquivo de configuracao: {value}")
