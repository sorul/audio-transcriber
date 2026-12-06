'''Temporary audio-only download adapter for YouTube.'''

import logging
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)


class DownloadError(RuntimeError):
  '''Audio download or extraction failed.'''


class AudioDownloader:
  '''Download audio to a temporary directory that is always removed.'''

  def __init__(self, url: str) -> None:
    self.url = url
    self._temporary: tempfile.TemporaryDirectory[str] | None = None

  def __enter__(self) -> Path:
    import yt_dlp

    self._temporary = tempfile.TemporaryDirectory(prefix='transcriber-')
    directory = Path(self._temporary.name)
    options = {
      'format': 'bestaudio/best',
      'outtmpl': str(directory / 'audio.%(ext)s'),
      'noplaylist': True,
      'quiet': True,
      'no_warnings': True,
      'overwrites': True,
    }
    try:
      with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(self.url, download=True)
        path = Path(ydl.prepare_filename(info))
      if not path.is_file():
        matches = tuple(directory.glob('audio.*'))
        if not matches:
          raise DownloadError('yt-dlp produced no audio file.')
        path = matches[0]
      logger.info('Downloaded temporary audio: %s', path.name)
      return path
    except yt_dlp.utils.DownloadError as exc:
      self.__exit__(None, None, None)
      raise DownloadError(
        f'Could not download YouTube audio: {exc}'
      ) from exc
    except BaseException:
      self.__exit__(None, None, None)
      raise

  def __exit__(self, *_args: object) -> None:
    if self._temporary is not None:
      self._temporary.cleanup()
      self._temporary = None
