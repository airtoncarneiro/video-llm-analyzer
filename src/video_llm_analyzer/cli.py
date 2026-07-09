from __future__ import annotations

import argparse
from pathlib import Path

from video_llm_analyzer.app import process_videos
from video_llm_analyzer.config import (
    DEFAULT_CONFIG_PATH,
    load_config,
    load_llm_config,
    merge_cli_args,
    merge_llm_cli_args,
)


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
    llm_group = parser.add_mutually_exclusive_group()
    llm_group.add_argument(
        "--llm",
        dest="llm_enabled",
        action="store_true",
        default=None,
        help="Envia os frames extraidos para o LLM.",
    )
    llm_group.add_argument(
        "--skip-llm",
        dest="llm_enabled",
        action="store_false",
        help="Nao envia os frames para o LLM.",
    )
    parser.add_argument("--llm-api-url", default=None)
    parser.add_argument("--llm-model", default=None)
    parser.add_argument("--prompt-file", type=Path, default=None)
    parser.add_argument("--output-file", type=Path, default=None)
    parser.add_argument("--system-prompt", default=None)
    parser.add_argument("--llm-timeout-seconds", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    extraction_config = merge_cli_args(load_config(args.config), args)
    llm_config = merge_llm_cli_args(load_llm_config(args.config), args)

    result = process_videos(extraction_config, llm_config)

    print(f"Configuracao: {args.config}")
    print(f"Min change ratio: {extraction_config.min_change_ratio}")
    print(f"Pixel threshold: {extraction_config.pixel_threshold}")
    print(f"Debug: {str(extraction_config.debug).lower()}")
    print(f"LLM: {str(llm_config.enabled).lower()}")
    print(f"Videos processados: {result.videos_processed}")
    print(f"Frames lidos: {result.frames_read}")
    print(f"Frames salvos: {result.frames_saved}")
    print(f"Requisicoes LLM: {result.llm_requests}")
    if result.output_file is not None:
        print(f"JSON salvo em: {result.output_file}")

    return 0
