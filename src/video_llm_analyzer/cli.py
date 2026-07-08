from __future__ import annotations

import argparse
from pathlib import Path

from video_llm_analyzer.config import DEFAULT_CONFIG_PATH, load_config, merge_cli_args
from video_llm_analyzer.extractor import extract_changed_frames


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extrai frames de videos quando ha mudanca visual relevante.",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--video-dir", type=Path, default=None)
    parser.add_argument("--frames-dir", type=Path, default=None)
    parser.add_argument(
        "--min-change-ratio",
        type=float,
        default=None,
        help="Percentual minimo de pixels alterados. Ex: 0.02 = 2%%.",
    )
    parser.add_argument(
        "--pixel-threshold",
        type=int,
        default=None,
        help="Diferenca minima por pixel, de 0 a 255.",
    )
    parser.add_argument("--image-ext", default=None, help="Extensao de saida: jpg, png, etc.")
    parser.add_argument(
        "--skip-first-frame",
        action="store_true",
        default=None,
        help="Nao grava automaticamente o primeiro frame de cada video.",
    )
    debug_group = parser.add_mutually_exclusive_group()
    debug_group.add_argument(
        "--debug",
        action="store_true",
        default=None,
        help="Mantem as imagens geradas na pasta de frames.",
    )
    debug_group.add_argument(
        "--no-debug",
        dest="debug",
        action="store_false",
        help="Exclui as imagens da pasta de frames ao terminar cada video.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    config = merge_cli_args(load_config(args.config), args)

    result = extract_changed_frames(config)

    print(f"Configuracao: {args.config}")
    print(f"Min change ratio: {config.min_change_ratio}")
    print(f"Pixel threshold: {config.pixel_threshold}")
    print(f"Debug: {str(config.debug).lower()}")
    print(f"Videos processados: {result.videos_processed}")
    print(f"Frames lidos: {result.frames_read}")
    print(f"Frames salvos: {result.frames_saved}")

    return 0
