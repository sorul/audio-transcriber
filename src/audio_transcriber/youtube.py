'''YouTube URL validation and transcript retrieval.'''

import logging
import re
from typing import Optional
from urllib.parse import parse_qs, urlparse

from audio_transcriber.models import TranscriptSegment

logger = logging.getLogger(__name__)
_VIDEO_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
_ALLOWED_HOSTS = {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be'}


class InvalidYouTubeURL(ValueError):
  '''The supplied URL is not a supported YouTube video URL.'''


class TranscriptUnavailable(Exception):
  '''The video has no captions for the requested language.'''


class TranscriptAccessError(RuntimeError):
  '''The caption provider rejected or failed the transcript request.'''


def extract_video_id(url: str) -> str:
  '''Validate supported YouTube video URL shapes and return its ID.'''

  parsed = urlparse(url.strip())
  host = (parsed.hostname or '').lower()
  if parsed.scheme not in {'http', 'https'} or host not in _ALLOWED_HOSTS:
    raise InvalidYouTubeURL('Expected a supported YouTube video URL.')
  video_id = ''
  if host == 'youtu.be':
    video_id = parsed.path.strip('/').split('/')[0]
  elif parsed.path == '/watch':
    video_id = parse_qs(parsed.query).get('v', [''])[0]
  elif parsed.path.startswith('/shorts/'):
    parts = parsed.path.split('/')
    video_id = parts[2] if len(parts) > 2 else ''
  if not _VIDEO_ID.fullmatch(video_id):
    raise InvalidYouTubeURL('The URL does not contain a valid video ID.')
  return video_id


def fetch_transcript(
  video_id: str, language: str = 'auto'
) -> tuple[tuple[TranscriptSegment, ...], Optional[str]]:
  '''Fetch manual or generated captions; only absence triggers fallback.'''

  from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
    YouTubeTranscriptApiException,
  )

  api = YouTubeTranscriptApi()
  try:
    available = api.list(video_id)
    if language != 'auto':
      transcript = available.find_transcript([language])
    else:
      choices = tuple(available)
      if not choices:
        raise TranscriptUnavailable('No captions are available.')
      transcript = next(
        (item for item in choices if not item.is_generated), choices[0]
      )
    fetched = transcript.fetch()
  except (NoTranscriptFound, TranscriptsDisabled) as exc:
    raise TranscriptUnavailable(str(exc)) from exc
  except YouTubeTranscriptApiException as exc:
    raise TranscriptAccessError(
      f'Could not retrieve YouTube captions: {exc}'
    ) from exc
  snippets = tuple(
    TranscriptSegment(
      start=float(item.start),
      end=float(item.start + item.duration),
      text=str(item.text),
    )
    for item in fetched.snippets
  )
  logger.info(
    'Retrieved %d caption segments (%s).',
    len(snippets), transcript.language_code,
  )
  return snippets, str(transcript.language_code)


def fetch_title(url: str) -> Optional[str]:
  '''Read video title without downloading media.'''

  try:
    import yt_dlp

    options = {'quiet': True, 'no_warnings': True, 'skip_download': True}
    with yt_dlp.YoutubeDL(options) as ydl:
      info = ydl.extract_info(url, download=False)
    title = info.get('title') if isinstance(info, dict) else None
    return str(title) if title else None
  except ImportError:
    logger.debug('Could not retrieve YouTube title.', exc_info=True)
    return None
  except (OSError, ValueError, yt_dlp.utils.DownloadError):
    logger.debug('Could not retrieve YouTube title.', exc_info=True)
    return None
