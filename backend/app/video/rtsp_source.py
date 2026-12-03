import time
import logging
from typing import Generator, Optional, Tuple
import cv2
import numpy as np
from backend.app.video.source import VideoSource, VideoMetadata, VideoFrame

logger = logging.getLogger(__name__)

class RTSPSource(VideoSource):
    """
    Live RTSP Network Stream Ingestion Source.
    Designed for 24/7 CCTV IP cameras with:
      - Automatic reconnect handling
      - Dropped frame tracking & health monitoring
      - Frame rate calculation
      - Configurable connection timeout & graceful shutdown
    """
    def __init__(
        self,
        rtsp_url: str,
        camera_id: str,
        source_id: Optional[str] = None,
        clock_offset_ms: int = 0,
        max_reconnect_attempts: int = 5,
        reconnect_delay_sec: float = 2.0,
        connection_timeout_sec: float = 10.0
    ):
        super().__init__(source_id=source_id or f"rtsp_{camera_id}", camera_id=camera_id, clock_offset_ms=clock_offset_ms)
        self.rtsp_url = rtsp_url
        self.max_reconnect_attempts = max_reconnect_attempts
        self.reconnect_delay_sec = reconnect_delay_sec
        self.connection_timeout_sec = connection_timeout_sec

        self._cap: Optional[cv2.VideoCapture] = None
        self._is_running = False
        self._total_frames_read = 0
        self._dropped_frames = 0
        self._last_frame_time = 0.0

    def open(self) -> bool:
        logger.info(f"[RTSP] Connecting to CCTV stream at {self.rtsp_url}...")
        self._cap = cv2.VideoCapture(self.rtsp_url, cv2.CAP_FFMPEG)
        if not self._cap.isOpened():
            self._is_opened = False
            return False

        self._is_opened = True
        self._is_running = True
        return True

    def close(self):
        self._is_running = False
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._is_opened = False
        logger.info(f"[RTSP] Disconnected stream for camera {self.camera_id}")

    def get_metadata(self) -> VideoMetadata:
        if not self._is_opened or self._cap is None:
            self.open()

        fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
        w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1920
        h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 1080

        return VideoMetadata(
            source_id=self.source_id,
            camera_id=self.camera_id,
            width=w,
            height=h,
            fps=fps,
            total_frames=-1,  # Live stream has indefinite frame count
            duration_sec=-1.0, # Live stream has indefinite duration
            codec="H264/RTSP"
        )

    def seek_frame(self, frame_number: int) -> bool:
        # Live streams do not support seeking
        return False

    def get_stream_health(self) -> dict:
        """Returns real-time streaming health telemetry."""
        return {
            "is_connected": self._is_opened,
            "total_frames_read": self._total_frames_read,
            "dropped_frames": self._dropped_frames,
            "drop_rate": (self._dropped_frames / max(1, self._total_frames_read + self._dropped_frames)),
            "last_frame_elapsed_sec": (time.time() - self._last_frame_time) if self._last_frame_time > 0 else 0.0
        }

    def read_frames(self, stride: int = 1) -> Generator[VideoFrame, None, None]:
        reconnect_attempts = 0
        frame_idx = 0
        start_time = time.time()

        while self._is_running:
            if not self._is_opened or self._cap is None:
                if reconnect_attempts >= self.max_reconnect_attempts:
                    logger.error(f"[RTSP] Maximum reconnect attempts reached for {self.camera_id}")
                    break
                logger.warning(f"[RTSP] Reconnecting attempt {reconnect_attempts + 1}/{self.max_reconnect_attempts}...")
                time.sleep(self.reconnect_delay_sec)
                if self.open():
                    reconnect_attempts = 0
                else:
                    reconnect_attempts += 1
                    continue

            ret, frame = self._cap.read()
            if not ret:
                self._dropped_frames += 1
                logger.warning(f"[RTSP] Frame grab dropped on camera {self.camera_id}")
                time.sleep(0.01)
                continue

            frame_idx += 1
            self._total_frames_read += 1
            self._last_frame_time = time.time()

            if stride > 1 and (frame_idx % stride != 0):
                continue

            current_time_sec = time.time() - start_time
            calibrated_time_sec = current_time_sec + self.clock_offset_sec
            h, w = frame.shape[:2]

            yield VideoFrame(
                source_id=self.source_id,
                camera_id=self.camera_id,
                frame_number=frame_idx,
                timestamp_sec=current_time_sec,
                calibrated_timestamp_sec=calibrated_time_sec,
                frame=frame,
                original_resolution=(w, h)
            )
