from pathlib import Path

from audio_transcriber.config import Settings


def test_environment_config_and_home_paths(monkeypatch: object) -> None:
  import os

  monkeypatch.setattr(
    os,
    'environ',
    {
      'TRANSCRIBER_MODEL': 'base',
      'TRANSCRIBER_OUTPUT_DIR': '~/transcripts',
    },
  )
  settings = Settings()
  assert settings.model == 'base'
  assert settings.output_dir == Path.home() / 'transcripts'
