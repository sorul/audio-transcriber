'''Typed domain objects used by the transcription pipeline.'''

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional


class TranscriptionMethod(str, Enum):
  '''Identify how transcript text was obtained.'''

  SUBTITLES = 'subtitles'
  WHISPER = 'whisper'


@dataclass(frozen=True)
class TranscriptSegment:
  '''A transcript segment with genuine source timestamps when available.'''

  start: Optional[float]
  end: Optional[float]
  text: str


@dataclass(frozen=True)
class TranscriptionResult:
  '''Normalized output from any transcription source.'''

  title: str
  segments: tuple[TranscriptSegment, ...]
  method: TranscriptionMethod
  language: Optional[str] = None
  source: Optional[str] = None

  @property
  def text(self) -> str:
    '''Return transcript text while preserving segment boundaries.'''

    texts = (segment.text.strip() for segment in self.segments)
    return '\n'.join(texts).strip()


@dataclass(frozen=True)
class ExportedFiles:
  '''Paths written for a transcript.'''

  text: Path
  subtitle: Optional[Path] = None
