import sys
from collections.abc import Iterator
from types import ModuleType, SimpleNamespace

import pytest

from audio_transcriber.youtube import (
  InvalidYouTubeURL,
  TranscriptAccessError,
  TranscriptUnavailable,
  extract_video_id,
  fetch_transcript,
)


@pytest.mark.parametrize(
  'url',
  [
    'https://www.youtube.com/watch?v=abcdefghijk',
    'https://youtu.be/abcdefghijk',
    'https://youtube.com/shorts/abcdefghijk',
  ],
)
def test_extract_video_id(url: str) -> None:
  assert extract_video_id(url) == 'abcdefghijk'


@pytest.mark.parametrize(
  'url',
  [
    'https://youtube.com.evil/watch?v=abcdefghijk',
    'https://youtube.com/watch?v=bad',
    'https://youtube.com/playlist?list=abcdefghijk',
    'file:///watch?v=abcdefghijk',
  ],
)
def test_reject_invalid_url(url: str) -> None:
  with pytest.raises(InvalidYouTubeURL):
    extract_video_id(url)


def test_caption_absence_is_distinguished_from_access_errors(
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  missing = type('NoTranscriptFound', (Exception,), {})
  disabled = type('TranscriptsDisabled', (Exception,), {})
  api_error = type('YouTubeTranscriptApiException', (Exception,), {})
  network = type('RequestBlocked', (api_error,), {})

  class Client:
    def list(self, *_args: object) -> object:
      raise missing('none')

  module = ModuleType('youtube_transcript_api')
  module.NoTranscriptFound = missing
  module.TranscriptsDisabled = disabled
  module.YouTubeTranscriptApiException = api_error
  module.YouTubeTranscriptApi = Client
  monkeypatch.setitem(sys.modules, 'youtube_transcript_api', module)
  with pytest.raises(TranscriptUnavailable):
    fetch_transcript('abcdefghijk')

  class BlockedClient:
    def list(self, *_args: object) -> object:
      raise network('blocked')

  module.YouTubeTranscriptApi = BlockedClient
  with pytest.raises(TranscriptAccessError):
    fetch_transcript('abcdefghijk')


def test_fetch_transcript_normalizes_real_timestamps(
  monkeypatch: pytest.MonkeyPatch,
) -> None:
  class Transcript:
    language_code = 'es'
    is_generated = False

    def fetch(self) -> object:
      return SimpleNamespace(
        snippets=[SimpleNamespace(start=1.2, duration=2.0, text='Hi')],
      )

  class TranscriptList:
    def find_transcript(self, _languages: list[str]) -> Transcript:
      return Transcript()

    def __iter__(self) -> Iterator[Transcript]:
      return iter([Transcript()])

  class Client:
    def list(self, *_args: object) -> TranscriptList:
      return TranscriptList()

  module = ModuleType('youtube_transcript_api')
  module.NoTranscriptFound = type('NoTranscriptFound', (Exception,), {})
  module.TranscriptsDisabled = type('TranscriptsDisabled', (Exception,), {})
  module.YouTubeTranscriptApiException = type(
    'YouTubeTranscriptApiException', (Exception,), {}
  )
  module.YouTubeTranscriptApi = Client
  monkeypatch.setitem(sys.modules, 'youtube_transcript_api', module)
  segments, language = fetch_transcript('abcdefghijk', 'es')
  assert segments[0].start == 1.2
  assert segments[0].end == 3.2
  assert language == 'es'
