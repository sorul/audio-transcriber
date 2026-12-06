'''Compatibility import for YouTube adapter functions.'''

from audio_transcriber.youtube import (
  InvalidYouTubeURL,
  TranscriptAccessError,
  TranscriptUnavailable,
  extract_video_id,
  fetch_title,
  fetch_transcript,
)

__all__ = [
  'InvalidYouTubeURL', 'TranscriptAccessError',
  'TranscriptUnavailable', 'extract_video_id',
  'fetch_title', 'fetch_transcript',
]
