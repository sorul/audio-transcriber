from pathlib import Path

import pytest

from audio_transcriber.config import Settings
from audio_transcriber.models import TranscriptSegment
from audio_transcriber.pipeline import TranscriptionPipeline
from audio_transcriber.youtube import TranscriptUnavailable


def test_youtube_falls_back_only_for_missing_captions(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
  import audio_transcriber.pipeline as pipeline

  monkeypatch.setattr(pipeline, 'fetch_title', lambda _url: 'Demo')
  monkeypatch.setattr(
    pipeline, 'fetch_transcript',
    lambda *_args: (_ for _ in ()).throw(TranscriptUnavailable('none')),
  )
  downloaded = tmp_path / 'audio.mp3'
  downloaded.touch()

  class Downloader:
    def __init__(self, _url: str) -> None:
      pass

    def __enter__(self) -> Path:
      return downloaded

    def __exit__(self, *_args: object) -> None:
      return None

  class Whisper:
    def __init__(self, _settings: Settings) -> None:
      pass

    def transcribe(
      self, _path: Path
    ) -> tuple[tuple[TranscriptSegment, ...], str]:
      return (TranscriptSegment(0.0, 1.0, 'Spoken'),), 'en'

  monkeypatch.setattr(pipeline, 'AudioDownloader', Downloader)
  monkeypatch.setattr(pipeline, 'WhisperTranscriber', Whisper)
  target = TranscriptionPipeline(Settings(output_dir=tmp_path)).transcribe(
    'https://youtu.be/abcdefghijk'
  )
  assert target.name == 'Demo.txt'
  assert target.read_text(encoding='utf-8') == 'Spoken\n'


def test_transcribe_result_returns_structured_youtube_result(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
  import audio_transcriber.pipeline as pipeline

  monkeypatch.setattr(pipeline, 'fetch_title', lambda _url: 'Demo')
  monkeypatch.setattr(
    pipeline, 'fetch_transcript',
    lambda *_args: ((TranscriptSegment(0.0, 1.0, 'Spoken'),), 'en'),
  )
  result = TranscriptionPipeline(
    Settings(output_dir=tmp_path)
  ).transcribe_result('https://youtu.be/abcdefghijk')
  assert result.title == 'Demo'
  assert result.text == 'Spoken'
  assert result.language == 'en'


def test_force_whisper_skips_captions(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
  import audio_transcriber.pipeline as pipeline

  def fail_fetch(*_args: object) -> object:
    raise AssertionError('captions must be skipped')

  monkeypatch.setattr(pipeline, 'fetch_transcript', fail_fetch)
  monkeypatch.setattr(pipeline, 'fetch_title', lambda _url: 'Forced')
  downloaded = tmp_path / 'audio.mp3'
  downloaded.touch()

  class Downloader:
    def __init__(self, _url: str) -> None:
      pass

    def __enter__(self) -> Path:
      return downloaded

    def __exit__(self, *_args: object) -> None:
      return None

  class Whisper:
    def __init__(self, _settings: Settings) -> None:
      pass

    def transcribe(
      self, _path: Path
    ) -> tuple[tuple[TranscriptSegment, ...], str]:
      return (TranscriptSegment(0.0, 1.0, 'New transcript'),), 'en'

  monkeypatch.setattr(pipeline, 'AudioDownloader', Downloader)
  monkeypatch.setattr(pipeline, 'WhisperTranscriber', Whisper)
  TranscriptionPipeline(Settings(output_dir=tmp_path)).transcribe(
    'https://youtu.be/abcdefghijk', force_whisper=True
  )


def test_local_audio_is_transcribed(
  tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
  import audio_transcriber.pipeline as pipeline

  source = tmp_path / 'speech.mp3'
  source.touch()

  class Whisper:
    def __init__(self, _settings: Settings) -> None:
      pass

    def transcribe(
      self, _path: Path
    ) -> tuple[tuple[TranscriptSegment, ...], str]:
      return (TranscriptSegment(0.0, 2.0, 'Local audio'),), 'en'

  monkeypatch.setattr(pipeline, 'WhisperTranscriber', Whisper)
  target = TranscriptionPipeline(
    Settings(output_dir=tmp_path)
  ).transcribe(str(source))
  assert target.name == 'speech.txt'
