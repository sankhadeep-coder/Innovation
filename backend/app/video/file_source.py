import cv2
import numpy as np
from pathlib import Path
from typing import Generator, Optional, Tuple
from backend.app.video.source import VideoSource, VideoMetadata, VideoFrame

class VideoFileSource(VideoSource):
    """
    Ingestion source for local CCTV recording files (MP4, AVI, MKV, MOV).
    Extracts frames with precise frame numbers, FPS, and calibrated timestamps.
    """
    def __init__(self, file_path: str, camera_id: str, source_id: Optional[str] = None, clock_offset_ms: int = 0):
        super().__init__(source_id=source_id or Path(file_path).name, camera_id=camera_id, clock_offset_ms=clock_offset_ms)
        self.file_path = str(file_path)
        self._cap: Optional[cv2.VideoCapture] = None
        self._metadata: Optional[VideoMetadata] = None

    def open(self) -> bool:
        path = Path(self.file_path)
        if not path.exists():
            raise FileNotFoundError(f"CCTV video file does not exist: {self.file_path}")
        if path.stat().st_size == 0:
            raise ValueError(f"CCTV video file is empty (0 bytes): {self.file_path}")

        self._cap = cv2.VideoCapture(self.file_path)
        if not self._cap.isOpened():
            self._is_opened = False
            raise IOError(f"Could not open CCTV video file: {self.file_path}")

        self._is_opened = True
        fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration_sec = total_frames / fps if fps > 0 else 0.0

        # FourCC codec string
        fourcc_int = int(self._cap.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((fourcc_int >> 8 * i) & 0xFF) for i in range(4)])

        self._metadata = VideoMetadata(
            source_id=self.source_id,
            camera_id=self.camera_id,
            width=w,
            height=h,
            fps=fps,
            total_frames=total_frames,
            duration_sec=duration_sec,
            codec=codec
        )
        return True

    def close(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._is_opened = False

    def get_metadata(self) -> VideoMetadata:
        if not self._is_opened or self._metadata is None:
            self.open()
        return self._metadata

    def seek_frame(self, frame_number: int) -> bool:
        if not self._is_opened or self._cap is None:
            self.open()
        return self._cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, frame_number - 1))

    def read_frames(self, stride: int = 1) -> Generator[VideoFrame, None, None]:
        if not self._is_opened or self._cap is None:
            self.open()

        meta = self._metadata
        fps = meta.fps
        w, h = meta.width, meta.height
        frame_idx = int(self._cap.get(cv2.CAP_PROP_POS_FRAMES))

        while self._cap.isOpened():
            ret, frame = self._cap.read()
            if not ret:
                break
            frame_idx += 1

            if stride > 1 and (frame_idx % stride != 0):
                continue

            raw_time_sec = frame_idx / fps
            calibrated_time_sec = raw_time_sec + self.clock_offset_sec

            yield VideoFrame(
                source_id=self.source_id,
                camera_id=self.camera_id,
                frame_number=frame_idx,
                timestamp_sec=raw_time_sec,
                calibrated_timestamp_sec=calibrated_time_sec,
                frame=frame,
                original_resolution=(w, h)
            )
