'''Coordinate source selection, transcription and output serialization.'''

import logging
from urllib.parse import urlparse
from pathlib import Path

from audio_transcriber.config import Settings
from audio_transcriber.models import (
  TranscriptionMethod,
  TranscriptionResult,
)
from audio_transcriber.services.downloader import AudioDownloader
from audio_transcriber.services.whisper import WhisperTranscriber
from audio_transcriber.utils.files import export_result
from audio_transcriber.youtube import (
  TranscriptUnavailable,
  extract_video_id,
  fetch_title,
  fetch_transcript,
)

logger = logging.getLogger(__name__)
_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.aac', '.wma'}


class TranscriptionPipeline:
  '''Run the captions-first YouTube or local-file workflow.'''

  def __init__(self, settings: Settings) -> None:
    self.settings = settings
    self.whisper = WhisperTranscriber(settings)

  def transcribe(
    self,
    source: str,
    force_whisper: bool = False,
    file_format: str = 'txt',
    overwrite: bool = False,
  ) -> Path:
    '''Transcribe input and return the path to the exported transcript.'''

    if _is_youtube(source):
      result = self._youtube(source, force_whisper)
    else:
      result = self._local(Path(source))
    return export_result(
      result, self.settings.output_dir, file_format, overwrite
    )

  def transcribe_result(self, url: str) -> TranscriptionResult:
    '''Transcribe a YouTube URL and return its structured result.'''

    extract_video_id(url)
    return self._youtube(url, force_whisper=False)

  def _youtube(self, url: str, force_whisper: bool) -> TranscriptionResult:
    video_id = extract_video_id(url)
    title = fetch_title(url) or video_id
    if not force_whisper:
      try:
        segments, language = fetch_transcript(
          video_id, self.settings.language
        )
        return TranscriptionResult(
          title, segments, TranscriptionMethod.SUBTITLES,
          language, url,
        )
      except TranscriptUnavailable as exc:
        logger.info(
          'No matching captions; using local Whisper: %s', exc
        )
    with AudioDownloader(url) as audio_path:
      segments, language = self.whisper.transcribe(audio_path)
    return TranscriptionResult(
      title, segments, TranscriptionMethod.WHISPER, language, url
    )

  def _local(self, audio_path: Path) -> TranscriptionResult:
    if audio_path.suffix.lower() not in _AUDIO_EXTENSIONS:
      raise ValueError(
        f'Unsupported audio file type: {audio_path.suffix}'
      )
    segments, language = self.whisper.transcribe(audio_path)
    return TranscriptionResult(
      audio_path.stem, segments, TranscriptionMethod.WHISPER,
      language, str(audio_path),
    )


def _is_youtube(source: str) -> bool:
  return urlparse(source).scheme.casefold() in {'http', 'https'}
