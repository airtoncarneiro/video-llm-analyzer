from __future__ import annotations

import configparser
from pathlib import Path

from video_llm_analyzer.extractor import ExtractionConfig


DEFAULT_CONFIG_PATH = Path("config.ini")
CONFIG_SECTION = "extraction"


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> ExtractionConfig:
    parser = configparser.ConfigParser()

    if config_path.exists():
        parser.read(config_path)

    section = parser[CONFIG_SECTION] if parser.has_section(CONFIG_SECTION) else {}

    return ExtractionConfig(
        video_dir=Path(section.get("video_dir", str(ExtractionConfig.video_dir))),
        frames_dir=Path(section.get("frames_dir", str(ExtractionConfig.frames_dir))),
        min_change_ratio=float(section.get("min_change_ratio", ExtractionConfig.min_change_ratio)),
        pixel_threshold=int(section.get("pixel_threshold", ExtractionConfig.pixel_threshold)),
        image_ext=section.get("image_ext", ExtractionConfig.image_ext),
        save_first_frame=_parse_bool(section.get("save_first_frame", ExtractionConfig.save_first_frame)),
        debug=_parse_bool(section.get("debug", ExtractionConfig.debug)),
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


def _parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value

    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False

    raise ValueError(f"Valor booleano invalido no arquivo de configuracao: {value}")
