from pathlib import Path

import pytest

from audio_transcriber.models import (
  TranscriptSegment,
  TranscriptionMethod,
  TranscriptionResult,
)
from audio_transcriber.utils.files import (
  OutputExistsError,
  export_result,
  render_srt,
  safe_stem,
)


def result() -> TranscriptionResult:
  return TranscriptionResult(
    'A title',
    (TranscriptSegment(1.25, 3.5, 'Hello.'),),
    TranscriptionMethod.WHISPER,
  )


def test_safe_stem_strips_paths_and_windows_reserved_names() -> None:
  assert safe_stem('../../CON') == 'transcription-CON'
  assert safe_stem('CON.txt').startswith('transcription-CON')
  long_stem = safe_stem('😀' * 100)
  assert len(long_stem.encode('utf-8')) <= 160
  assert '/' not in safe_stem('bad/name?:')


def test_export_is_collision_safe_and_overwrite_is_explicit(
  tmp_path: Path,
) -> None:
  path = export_result(result(), tmp_path)
  assert path.read_text(encoding='utf-8') == 'Hello.\n'
  with pytest.raises(OutputExistsError):
    export_result(result(), tmp_path)
  export_result(result(), tmp_path, overwrite=True)


def test_srt_keeps_real_times_and_refuses_missing_times() -> None:
  assert '00:00:01,250 --> 00:00:03,500' in render_srt(result())
  untimed = TranscriptionResult(
    'Untimed', (TranscriptSegment(None, None, 'text'),),
    TranscriptionMethod.SUBTITLES,
  )
  with pytest.raises(ValueError, match='genuine'):
    render_srt(untimed)
