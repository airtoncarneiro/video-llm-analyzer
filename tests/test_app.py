import json
import logging
from pathlib import Path

from video_llm_analyzer.app import process_videos
from video_llm_analyzer.config import load_llm_config
from video_llm_analyzer.extractor import ExtractionConfig, VideoExtractionResult
from video_llm_analyzer.llm import LLMConfig
import video_llm_analyzer.app as app_module


class FakeLLMClient:
    def __init__(self, config):
        self.config = config

    def analyze_images(self, image_paths, prompt):
        return {
            "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
            "terminal_aberto": True,
        }

    def synthesize_json(self, payload, prompt):
        return {
            "video.mp4": {
                "get-date": "Wednesday, July 1, 2026 3:32:45 PM",
                "terminal_aberto": True,
                "total_frames": 1,
                "frames_enviados_llm": 1,
            }
        }


def test_colored_formatter_adds_ansi_sequences_for_terminal_output():
    formatter = app_module.ColoredFormatter("%(asctime)s - %(levelname)s - %(message)s")
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello world",
        args=(),
        exc_info=None,
    )

    formatted = formatter.format(record)

    assert "\x1b[" in formatted
    assert "INFO" in formatted
    assert "hello world" in formatted


def test_colored_formatter_highlights_pipeline_messages():
    formatter = app_module.ColoredFormatter("%(message)s")
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Salvando JSON detalhado em output/analysis.json",
        args=(),
        exc_info=None,
    )

    formatted = formatter.format(record)

    assert "\033[92m" in formatted
    assert "Salvando JSON detalhado" in formatted


def test_process_videos_writes_one_analysis_entry_per_saved_frame(monkeypatch, tmp_path):
    video_path = tmp_path / "video.mp4"
    video_path.write_bytes(b"video")

    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    frame_a = frames_dir / "sample_frame_a.jpg"
    frame_b = frames_dir / "sample_frame_b.jpg"
    frame_a.write_bytes(b"a")
    frame_b.write_bytes(b"b")

    monkeypatch.setattr(app_module, "discover_videos", lambda _: [video_path])
    monkeypatch.setattr(
        app_module,
        "extract_changed_frames_from_video",
        lambda video_path, config: VideoExtractionResult(
            video_path=video_path,
            frames_read=2,
            frames_saved=2,
            saved_frame_paths=[frame_a, frame_b],
        ),
    )
    monkeypatch.setattr(app_module, "load_prompt", lambda _: "prompt")
    monkeypatch.setattr(app_module, "LLMClient", FakeLLMClient)

    extraction_config = ExtractionConfig(
        video_dir=tmp_path / "videos",
        frames_dir=frames_dir,
        debug=True,
    )
    llm_config = LLMConfig(enabled=True, output_file=tmp_path / "output" / "analysis.json")

    result = process_videos(extraction_config, llm_config)

    assert result.llm_requests == 2

    saved_payload = json.loads(llm_config.output_file.read_text(encoding="utf-8"))
    video_result = saved_payload["videos"][0]

    assert len(video_result["analysis"]) == 2
    assert video_result["analysis"][0]["frame"] == frame_a.name
    assert video_result["analysis"][1]["frame"] == frame_b.name


def test_process_videos_writes_synthesized_json_after_processing(monkeypatch, tmp_path):
    video_path = tmp_path / "video.mp4"
    video_path.write_bytes(b"video")

    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    frame_path = frames_dir / "sample_frame.jpg"
    frame_path.write_bytes(b"frame")

    class SynthesisLLMClient(FakeLLMClient):
        def synthesize_json(self, payload, prompt):
            return {
                "video.mp4": {
                    "get-date": "2026-07-09 10:00:00",
                    "terminal_aberto": True,
                    "total_frames": 1,
                    "frames_enviados_llm": 1,
                }
            }

    monkeypatch.setattr(app_module, "discover_videos", lambda _: [video_path])
    monkeypatch.setattr(
        app_module,
        "extract_changed_frames_from_video",
        lambda video_path, config: VideoExtractionResult(
            video_path=video_path,
            frames_read=1,
            frames_saved=1,
            saved_frame_paths=[frame_path],
        ),
    )
    monkeypatch.setattr(app_module, "load_prompt", lambda _: "prompt")
    monkeypatch.setattr(app_module, "LLMClient", SynthesisLLMClient)

    extraction_config = ExtractionConfig(
        video_dir=tmp_path / "videos",
        frames_dir=frames_dir,
        debug=True,
    )
    llm_config = LLMConfig(
        enabled=True,
        output_file=tmp_path / "output" / "analysis.json",
        synthesized_output_file=tmp_path / "output" / "analysis_synthesized.json",
    )

    process_videos(extraction_config, llm_config)

    synthesized_path = llm_config.synthesized_output_file
    assert synthesized_path.exists()

    synthesized_payload = json.loads(synthesized_path.read_text(encoding="utf-8"))
    assert synthesized_payload["video.mp4"]["terminal_aberto"] is True
    assert synthesized_payload["video.mp4"]["total_frames"] == 1


def test_load_llm_config_reads_synthesis_prompt_and_output_path(tmp_path):
    config_path = tmp_path / "config.ini"
    config_path.write_text(
        "[llm]\n"
        "prompt_file = prompts/prompt.md\n"
        "output_file = output/analysis.json\n"
        "synthesis_prompt_file = prompts/synthesis.md\n"
        "synthesized_output_file = output/analysis_synthesized.json\n",
        encoding="utf-8",
    )

    llm_config = load_llm_config(config_path)

    assert llm_config.synthesis_prompt_file == Path("prompts/synthesis.md")
    assert llm_config.synthesized_output_file == Path("output/analysis_synthesized.json")
