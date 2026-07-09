import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cv2
import numpy as np

from video_llm_analyzer.app import normalize_video_analysis, process_videos
from video_llm_analyzer.config import load_config, load_llm_config
from video_llm_analyzer.extractor import (
    ExtractionConfig,
    clear_frames_dir,
    discover_videos,
    extract_changed_frames,
    frame_changed,
)
from video_llm_analyzer.llm import LLMConfig, parse_llm_json_response


class ExtractorTest(unittest.TestCase):
    def test_discover_videos_filters_supported_extensions(self) -> None:
        with TemporaryDirectory() as temp_dir:
            tmp_path = Path(temp_dir)
            (tmp_path / "a.mp4").touch()
            (tmp_path / "b.mov").touch()
            (tmp_path / "notes.txt").touch()

            self.assertEqual(discover_videos(tmp_path), [tmp_path / "a.mp4", tmp_path / "b.mov"])

    def test_discover_videos_walks_subdirectories(self) -> None:
        with TemporaryDirectory() as temp_dir:
            tmp_path = Path(temp_dir)
            nested_dir = tmp_path / "subdir"
            nested_dir.mkdir()
            (tmp_path / "root.mp4").touch()
            (nested_dir / "nested.mov").touch()
            (nested_dir / "notes.txt").touch()

            self.assertEqual(
                discover_videos(tmp_path),
                [tmp_path / "root.mp4", nested_dir / "nested.mov"],
            )

    def test_frame_changed_uses_configurable_thresholds(self) -> None:
        previous = np.zeros((10, 10, 3), dtype=np.uint8)
        current = previous.copy()
        current[:5, :, :] = 255

        self.assertTrue(
            frame_changed(
                previous_frame=previous,
                current_frame=current,
                min_change_ratio=0.49,
                pixel_threshold=30,
            )
        )
        self.assertFalse(
            frame_changed(
                previous_frame=previous,
                current_frame=current,
                min_change_ratio=0.51,
                pixel_threshold=30,
            )
        )

    def test_load_config_reads_defaults_from_file(self) -> None:
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.ini"
            config_path.write_text(
                "\n".join(
                    [
                        "[extraction]",
                        "video_dir = input_videos",
                        "frames_dir = output_frames",
                        "min_change_ratio = 0.005",
                        "pixel_threshold = 20",
                        "image_ext = png",
                        "save_first_frame = false",
                        "debug = false",
                        "",
                        "[llm]",
                        "enabled = false",
                        "api_url = http://localhost:1234/api/v1/chat",
                        "model = qwen/qwen3-vl-8b",
                        "prompt_file = custom_prompt.md",
                        "output_file = custom_output/result.json",
                        "system_prompt = Retorne somente JSON.",
                        "timeout_seconds = 120",
                    ]
                ),
                encoding="utf-8",
            )

            config = load_config(config_path)
            llm_config = load_llm_config(config_path)

            self.assertEqual(config.video_dir, Path("input_videos"))
            self.assertEqual(config.frames_dir, Path("output_frames"))
            self.assertEqual(config.min_change_ratio, 0.005)
            self.assertEqual(config.pixel_threshold, 20)
            self.assertEqual(config.image_ext, "png")
            self.assertFalse(config.save_first_frame)
            self.assertFalse(config.debug)
            self.assertFalse(llm_config.enabled)
            self.assertEqual(llm_config.api_url, "http://localhost:1234/api/v1/chat")
            self.assertEqual(llm_config.model, "qwen/qwen3-vl-8b")
            self.assertEqual(llm_config.prompt_file, Path("custom_prompt.md"))
            self.assertEqual(llm_config.output_file, Path("custom_output/result.json"))
            self.assertEqual(llm_config.system_prompt, "Retorne somente JSON.")
            self.assertEqual(llm_config.timeout_seconds, 120)

    def test_clear_frames_dir_preserves_hidden_files(self) -> None:
        with TemporaryDirectory() as temp_dir:
            frames_dir = Path(temp_dir)
            (frames_dir / ".gitkeep").touch()
            (frames_dir / "video_frame_000001.jpg").touch()
            (frames_dir / "video_frame_000002.png").touch()

            clear_frames_dir(frames_dir)

            self.assertEqual(sorted(path.name for path in frames_dir.iterdir()), [".gitkeep"])

    def test_extract_changed_frames_clears_existing_images_on_start_when_debug_is_false(self) -> None:
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            video_dir = root / "video"
            frames_dir = root / "frames"
            video_dir.mkdir()
            frames_dir.mkdir()
            (frames_dir / ".gitkeep").touch()
            (frames_dir / "old_frame.jpg").touch()

            result = extract_changed_frames(
                ExtractionConfig(video_dir=video_dir, frames_dir=frames_dir, debug=False)
            )

            self.assertEqual(result.videos_processed, 0)
            self.assertEqual(sorted(path.name for path in frames_dir.iterdir()), [".gitkeep"])

    def test_parse_llm_json_response_reads_local_chat_output(self) -> None:
        response = {
            "output": [
                {
                    "type": "message",
                    "content": '[{"imagem": "frame", "get-date": "2026-07-08", "terminal_aberto": true}]',
                }
            ]
        }

        parsed = parse_llm_json_response(response)

        self.assertEqual(parsed[0]["imagem"], "frame")
        self.assertTrue(parsed[0]["terminal_aberto"])

    def test_parse_llm_json_response_extracts_json_from_markdown(self) -> None:
        response = {
            "output": [
                {
                    "type": "message",
                    "content": '```json\n{"ok": true}\n```',
                }
            ]
        }

        self.assertEqual(parse_llm_json_response(response), {"ok": True})

    def test_normalize_video_analysis_keeps_consolidated_object(self) -> None:
        analysis = normalize_video_analysis(
            {
                "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
                "terminal_aberto": "false",
            }
        )

        self.assertEqual(
            analysis,
            {
                "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
                "terminal_aberto": False,
            },
        )

    def test_normalize_video_analysis_collapses_per_frame_list(self) -> None:
        analysis = normalize_video_analysis(
            [
                {
                    "imagem": "video_frame_000001",
                    "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
                    "terminal_aberto": True,
                },
                {
                    "imagem": "video_frame_000447",
                    "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
                    "terminal_aberto": False,
                },
            ]
        )

        self.assertEqual(
            analysis,
            {
                "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
                "terminal_aberto": False,
            },
        )

    def test_process_videos_writes_frame_metadata_to_aggregated_json(self) -> None:
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            video_dir = root / "video"
            frames_dir = root / "frames"
            output_file = root / "output" / "analysis.json"
            prompt_file = root / "prompt.md"
            video_dir.mkdir()
            frames_dir.mkdir()
            prompt_file.write_text("Retorne JSON.", encoding="utf-8")

            video_path = video_dir / "sample.mp4"
            writer = cv2.VideoWriter(
                str(video_path),
                cv2.VideoWriter_fourcc(*"mp4v"),
                1,
                (8, 8),
            )
            writer.write(np.zeros((8, 8, 3), dtype=np.uint8))
            writer.write(np.full((8, 8, 3), 255, dtype=np.uint8))
            writer.release()

            class FakeLLMClient:
                def __init__(self, config: LLMConfig) -> None:
                    self.config = config

                def analyze_images(self, image_paths: list[Path], prompt: str) -> dict[str, object]:
                    return {"get-date": "2026-07-08", "terminal_aberto": True}

                def synthesize_json(self, payload: object, prompt: str) -> dict[str, object]:
                    return {
                        "sample.mp4": {
                            "get-date": "2026-07-08",
                            "terminal_aberto": True,
                            "total_frames": 2,
                            "frames_enviados_llm": 2,
                        }
                    }

            with patch("video_llm_analyzer.app.LLMClient", FakeLLMClient):
                process_videos(
                    ExtractionConfig(
                        video_dir=video_dir,
                        frames_dir=frames_dir,
                        min_change_ratio=0.001,
                        pixel_threshold=1,
                        debug=True,
                    ),
                    LLMConfig(prompt_file=prompt_file, output_file=output_file),
                )

            payload = json.loads(output_file.read_text(encoding="utf-8"))
            video_payload = payload["videos"][0]

            self.assertEqual(video_payload["video"], "sample.mp4")
            self.assertEqual(video_payload["total_frames"], 2)
            self.assertEqual(video_payload["frames_enviados_llm"], 2)
            self.assertEqual(len(video_payload["analysis"]), 2)
            self.assertEqual(video_payload["analysis"][0]["analysis"]["get-date"], "2026-07-08")


if __name__ == "__main__":
    unittest.main()
