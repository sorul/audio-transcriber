import sys
from pathlib import Path
from types import ModuleType

from audio_transcriber.services.downloader import AudioDownloader


def test_temporary_audio_is_removed_after_context(
  tmp_path: Path, monkeypatch: object
) -> None:
  class YDL:
    def __init__(self, options: dict[str, object]) -> None:
      self.options = options

    def __enter__(self) -> 'YDL':
      return self

    def __exit__(self, *_args: object) -> None:
      return None

    def extract_info(self, _url: str, download: bool) -> dict[str, str]:
      assert download
      template = str(self.options['outtmpl'])
      path = Path(template.replace('%(ext)s', 'webm'))
      path.touch()
      return {'_filename': str(path)}

    def prepare_filename(self, info: dict[str, str]) -> str:
      return info['_filename']

  module = ModuleType('yt_dlp')
  module.YoutubeDL = YDL
  module.utils = type('utils', (), {'DownloadError': RuntimeError})
  monkeypatch.setitem(sys.modules, 'yt_dlp', module)
  with AudioDownloader('https://youtu.be/abcdefghijk') as audio:
    assert audio.exists()
    temporary_directory = audio.parent
  assert not temporary_directory.exists()


def test_download_error_cleans_temporary_directory(
  monkeypatch: object,
) -> None:
  import pytest

  from audio_transcriber.services.downloader import DownloadError

  native_error = type('NativeDownloadError', (Exception,), {})
  observed: dict[str, Path] = {}

  class YDL:
    def __init__(self, options: dict[str, object]) -> None:
      template = str(options['outtmpl'])
      observed['directory'] = Path(template).parent

    def __enter__(self) -> 'YDL':
      return self

    def __exit__(self, *_args: object) -> None:
      return None

    def extract_info(self, *_args: object, **_kwargs: object) -> object:
      raise native_error('download blocked')

  module = ModuleType('yt_dlp')
  module.YoutubeDL = YDL
  module.utils = type('utils', (), {'DownloadError': native_error})
  monkeypatch.setitem(sys.modules, 'yt_dlp', module)
  with pytest.raises(DownloadError):
    with AudioDownloader('https://youtu.be/abcdefghijk'):
      raise AssertionError('download should fail')
  assert not observed['directory'].exists()
