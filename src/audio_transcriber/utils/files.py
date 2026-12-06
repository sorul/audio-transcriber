'''Safe transcript filenames and atomic output serialization.'''

import os
import re
import tempfile
from pathlib import Path

from audio_transcriber.models import TranscriptionResult

_INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {
  'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)),
  *(f'LPT{i}' for i in range(1, 10)),
}
_MAX_STEM_BYTES = 160


class OutputExistsError(FileExistsError):
  '''Output path already exists and overwrite was not requested.'''


def safe_stem(title: str) -> str:
  '''Return a portable filename stem without traversal or reserved names.'''

  stem = _INVALID.sub('_', Path(title).name).strip(' ._')
  stem = re.sub(r'\s+', ' ', stem)
  reserved_base = stem.split('.', maxsplit=1)[0].rstrip(' .').upper()
  if reserved_base in _RESERVED:
    stem = f'transcription-{stem}'
  stem = _truncate_utf8(stem, _MAX_STEM_BYTES)
  return stem or 'transcription'


def _truncate_utf8(value: str, max_bytes: int) -> str:
  encoded = value.encode('utf-8')[:max_bytes]
  while encoded:
    try:
      return encoded.decode('utf-8')
    except UnicodeDecodeError as exc:
      encoded = encoded[:exc.start]
  return ''


def output_path(directory: Path, title: str, extension: str) -> Path:
  '''Build a normalized output path.'''

  return directory / f'{safe_stem(title)}.{extension}'


def _srt_timestamp(seconds: float) -> str:
  milliseconds = max(0, round(seconds * 1000))
  hours, remainder = divmod(milliseconds, 3_600_000)
  minutes, remainder = divmod(remainder, 60_000)
  whole_seconds, millis = divmod(remainder, 1000)
  return f'{hours:02}:{minutes:02}:{whole_seconds:02},{millis:03}'


def render_srt(result: TranscriptionResult) -> str:
  '''Render only real source timestamps; never synthesize timing data.'''

  lines: list[str] = []
  for index, segment in enumerate(result.segments, start=1):
    if segment.start is None or segment.end is None:
      raise ValueError('SRT export requires genuine segment timestamps.')
    lines.extend([
      str(index),
      f'{_srt_timestamp(segment.start)} --> '
      f'{_srt_timestamp(segment.end)}',
      segment.text.strip(),
      '',
    ])
  return '\n'.join(lines)


def _atomic_write(path: Path, content: str, overwrite: bool) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  descriptor, temporary_name = tempfile.mkstemp(
    prefix=f'.{path.stem}-', suffix='.tmp', dir=path.parent
  )
  temporary = Path(temporary_name)
  try:
    with os.fdopen(
      descriptor, 'w', encoding='utf-8', newline='\n'
    ) as stream:
      stream.write(content)
    if overwrite:
      os.replace(temporary, path)
    else:
      try:
        os.link(temporary, path)
      except FileExistsError as exc:
        raise OutputExistsError(str(path)) from exc
      temporary.unlink()
  finally:
    temporary.unlink(missing_ok=True)


def export_result(
  result: TranscriptionResult,
  directory: Path,
  file_format: str = 'txt',
  overwrite: bool = False,
) -> Path:
  '''Atomically export TXT or SRT without accidental clobbering.'''

  if file_format not in {'txt', 'srt'}:
    raise ValueError('Format must be txt or srt.')
  destination = output_path(directory, result.title, file_format)
  content = result.text + ('\n' if result.text else '')
  if file_format == 'srt':
    content = render_srt(result)
  _atomic_write(destination, content, overwrite)
  return destination
