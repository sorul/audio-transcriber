'''Local Faster Whisper adapter with explicit device fallback policy.'''

import logging
from pathlib import Path
from typing import Optional

from audio_transcriber.config import Settings
from audio_transcriber.models import TranscriptSegment

logger = logging.getLogger(__name__)


class WhisperError(RuntimeError):
  '''The local model could not transcribe the selected audio.'''


class WhisperTranscriber:
  '''Load and run Faster Whisper using the configured local cache.'''

  def __init__(self, settings: Settings) -> None:
    self.settings = settings

  def transcribe(
    self, audio_path: Path
  ) -> tuple[tuple[TranscriptSegment, ...], Optional[str]]:
    '''Transcribe audio, retrying on CPU only for automatic device mode.'''

    if not audio_path.is_file():
      raise FileNotFoundError(f'Audio file does not exist: {audio_path}')
    device = self._select_device()
    try:
      return self._run(audio_path, device)
    except Exception as exc:
      if (
        self.settings.device != 'auto'
        or device == 'cpu'
        or not _is_cuda_failure(exc)
      ):
        raise WhisperError(
          f'Whisper failed on {device}: {exc}'
        ) from exc
      logger.warning(
        'CUDA transcription failed; retrying on CPU: %s', exc
      )
      try:
        return self._run(audio_path, 'cpu')
      except Exception as cpu_exc:
        raise WhisperError(
          f'Whisper failed on CUDA and CPU: {cpu_exc}'
        ) from cpu_exc

  def _select_device(self) -> str:
    if self.settings.device != 'auto':
      return self.settings.device
    try:
      import ctranslate2  # type: ignore[import-untyped]

      supported = ctranslate2.get_supported_compute_types('cuda')
      if ctranslate2.get_cuda_device_count() > 0 and supported:
        return 'cuda'
    except (ImportError, RuntimeError, ValueError) as exc:
      logger.info('CUDA unavailable; using CPU: %s', exc)
    logger.info('CUDA unavailable or incompatible; using CPU.')
    return 'cpu'

  def _run(
    self, audio_path: Path, device: str
  ) -> tuple[tuple[TranscriptSegment, ...], Optional[str]]:
    from faster_whisper import (
      WhisperModel,
    )

    self.settings.model_cache.mkdir(parents=True, exist_ok=True)
    compute_type = self.settings.compute_type
    if compute_type == 'auto':
      compute_type = 'float16' if device == 'cuda' else 'int8'
    model = WhisperModel(
      self.settings.model,
      device=device,
      compute_type=compute_type,
      download_root=str(self.settings.model_cache),
    )
    segments, info = model.transcribe(
      str(audio_path),
      language=(
        None if self.settings.language == 'auto'
        else self.settings.language
      ),
      vad_filter=self.settings.vad_filter,
    )
    # Iterate here so lazy CUDA failures remain inside fallback handling.
    normalized = tuple(
      TranscriptSegment(
        start=float(segment.start),
        end=float(segment.end),
        text=str(segment.text).strip(),
      )
      for segment in segments
      if str(segment.text).strip()
    )
    return normalized, str(info.language) if info.language else None


def _is_cuda_failure(error: Exception) -> bool:
  message = str(error).casefold()
  indicators = (
    'cuda', 'cudnn', 'cublas', 'gpu', 'out of memory',
    'target device', 'compute type',
  )
  return any(indicator in message for indicator in indicators)
