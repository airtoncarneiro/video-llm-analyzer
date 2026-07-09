import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from video_llm_analyzer.config import load_config
from video_llm_analyzer.extractor import (
    ExtractionConfig,
    clear_frames_dir,
    discover_videos,
    extract_changed_frames,
    frame_changed,
)


class ExtractorTest(unittest.TestCase):
    def test_discover_videos_filters_supported_extensions(self) -> None:
        with TemporaryDirectory() as temp_dir:
            tmp_path = Path(temp_dir)
            (tmp_path / "a.mp4").touch()
            (tmp_path / "b.mov").touch()
            (tmp_path / "notes.txt").touch()

            self.assertEqual(discover_videos(tmp_path), [tmp_path / "a.mp4", tmp_path / "b.mov"])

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
                    ]
                ),
                encoding="utf-8",
            )

            config = load_config(config_path)

            self.assertEqual(config.video_dir, Path("input_videos"))
            self.assertEqual(config.frames_dir, Path("output_frames"))
            self.assertEqual(config.min_change_ratio, 0.005)
            self.assertEqual(config.pixel_threshold, 20)
            self.assertEqual(config.image_ext, "png")
            self.assertFalse(config.save_first_frame)
            self.assertFalse(config.debug)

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


if __name__ == "__main__":
    unittest.main()
