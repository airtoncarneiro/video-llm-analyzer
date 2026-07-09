from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


VIDEO_EXTENSIONS = {
    ".avi",
    ".m4v",
    ".mkv",
    ".mov",
    ".mp4",
    ".mpeg",
    ".mpg",
    ".webm",
    ".wmv",
}


@dataclass(frozen=True)
class ExtractionConfig:
    video_dir: Path = Path("video")
    frames_dir: Path = Path("frames")
    min_change_ratio: float = 0.005
    pixel_threshold: int = 20
    image_ext: str = "jpg"
    save_first_frame: bool = True
    debug: bool = True


@dataclass(frozen=True)
class ExtractionResult:
    videos_processed: int
    frames_read: int
    frames_saved: int


@dataclass(frozen=True)
class VideoExtractionResult:
    video_path: Path
    frames_read: int
    frames_saved: int
    saved_frame_paths: list[Path]


def discover_videos(video_dir: Path) -> list[Path]:
    if not video_dir.exists():
        return []

    return sorted(
        path
        for path in video_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    )


def extract_changed_frames(config: ExtractionConfig) -> ExtractionResult:
    _validate_config(config)
    config.frames_dir.mkdir(parents=True, exist_ok=True)

    if not config.debug:
        clear_frames_dir(config.frames_dir)

    videos_processed = 0
    frames_read = 0
    frames_saved = 0

    for video_path in discover_videos(config.video_dir):
        try:
            video_result = extract_changed_frames_from_video(video_path, config)
            videos_processed += 1
            frames_read += video_result.frames_read
            frames_saved += video_result.frames_saved
        finally:
            if not config.debug:
                clear_frames_dir(config.frames_dir)

    return ExtractionResult(
        videos_processed=videos_processed,
        frames_read=frames_read,
        frames_saved=frames_saved,
    )


def extract_changed_frames_from_video(
    video_path: Path, config: ExtractionConfig
) -> VideoExtractionResult:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Nao foi possivel abrir o video: {video_path}")

    frames_read = 0
    frames_saved = 0
    saved_frame_paths: list[Path] = []
    last_saved_frame: np.ndarray | None = None

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break

            frames_read += 1
            should_save = False

            if last_saved_frame is None:
                should_save = config.save_first_frame
            else:
                should_save = frame_changed(
                    previous_frame=last_saved_frame,
                    current_frame=frame,
                    min_change_ratio=config.min_change_ratio,
                    pixel_threshold=config.pixel_threshold,
                )

            if should_save:
                frames_saved += 1
                saved_frame_path = _write_frame(
                    frame=frame,
                    output_dir=config.frames_dir,
                    video_path=video_path,
                    frame_number=frames_read,
                    image_ext=config.image_ext,
                )
                saved_frame_paths.append(saved_frame_path)
                last_saved_frame = frame
            elif last_saved_frame is None:
                last_saved_frame = frame
    finally:
        capture.release()

    return VideoExtractionResult(
        video_path=video_path,
        frames_read=frames_read,
        frames_saved=frames_saved,
        saved_frame_paths=saved_frame_paths,
    )


def frame_changed(
    previous_frame: np.ndarray,
    current_frame: np.ndarray,
    min_change_ratio: float,
    pixel_threshold: int,
) -> bool:
    previous_gray = cv2.cvtColor(previous_frame, cv2.COLOR_BGR2GRAY)
    current_gray = cv2.cvtColor(current_frame, cv2.COLOR_BGR2GRAY)

    difference = cv2.absdiff(previous_gray, current_gray)
    changed_pixels = np.count_nonzero(difference >= pixel_threshold)
    change_ratio = changed_pixels / difference.size

    return change_ratio >= min_change_ratio


def _write_frame(
    frame: np.ndarray,
    output_dir: Path,
    video_path: Path,
    frame_number: int,
    image_ext: str,
) -> Path:
    extension = image_ext.lower().lstrip(".")
    output_path = output_dir / f"{video_path.stem}_frame_{frame_number:06d}.{extension}"

    if not cv2.imwrite(str(output_path), frame):
        raise RuntimeError(f"Nao foi possivel gravar o frame: {output_path}")

    return output_path


def clear_frames_dir(frames_dir: Path) -> None:
    if not frames_dir.exists():
        return

    for path in frames_dir.iterdir():
        if path.is_file() and not path.name.startswith("."):
            path.unlink()


def _validate_config(config: ExtractionConfig) -> None:
    if not 0 <= config.min_change_ratio <= 1:
        raise ValueError("min_change_ratio deve estar entre 0 e 1.")

    if not 0 <= config.pixel_threshold <= 255:
        raise ValueError("pixel_threshold deve estar entre 0 e 255.")

    if not config.image_ext.strip("."):
        raise ValueError("image_ext nao pode ser vazio.")
