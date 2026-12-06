from pathlib import Path

from typer.testing import CliRunner

from audio_transcriber.cli import app


def test_cli_exposes_commands() -> None:
  result = CliRunner().invoke(app, ['--help'])
  assert result.exit_code == 0
  assert 'youtube' in result.stdout
  assert 'file' in result.stdout
  assert 'transcribe' in result.stdout
  assert 'web' in result.stdout


def test_web_command_starts_and_opens_local_app(monkeypatch: object) -> None:
  import audio_transcriber.cli as cli

  observed: list[str] = []
  monkeypatch.setattr(
    cli, 'start_web_app', lambda _settings: observed.append('start')
  )
  result = CliRunner().invoke(app, ['web'])
  assert result.exit_code == 0
  assert observed == ['start']


def test_make_helpers_use_argv_not_shell_expansion() -> None:
  makefile = Path('Makefile').read_text(encoding='utf-8')
  helper = Path('src/audio_transcriber/make_transcribe.py').read_text(
    encoding='utf-8'
  )
  assert 'audio_transcriber.make_transcribe' in makefile
  assert 'shlex.split' in helper
  assert 'shell=True' not in helper


def test_make_helper_keeps_untrusted_input_as_one_argument(
  monkeypatch: object,
) -> None:
  import os
  from types import SimpleNamespace

  from audio_transcriber import make_transcribe

  values = {
    'TRANSCRIBER_MAKE_INPUT': 'audio; echo unsafe.mp3',
    'TRANSCRIBER_MAKE_ARGS': (
      '--verbose --language es --output \"C:\\Program Files\\Audio\\out dir\"'
    ),
  }
  monkeypatch.setattr(os, 'environ', values)
  captured: list[str] = []

  def fake_run(args: list[str], check: bool) -> SimpleNamespace:
    assert check is False
    captured.extend(args)
    return SimpleNamespace(returncode=0)

  monkeypatch.setattr(make_transcribe.subprocess, 'run', fake_run)
  assert make_transcribe.main() == 0
  assert 'audio; echo unsafe.mp3' in captured
  assert '--verbose' in captured
  assert '--language' in captured
  assert 'C:\\Program Files\\Audio\\out dir' in captured
  assert 'shell=True' not in captured


def test_cli_bad_configuration_is_reported(
  monkeypatch: object,
) -> None:
  from typer.testing import CliRunner

  result = CliRunner().invoke(
    app,
    ['transcribe', 'audio.mp3', '--model', 'unknown-model'],
  )
  assert result.exit_code == 1
  assert 'Error:' in result.stderr


def test_cli_explicit_model_overrides_environment(
  tmp_path: Path,
  monkeypatch: object,
) -> None:
  import audio_transcriber.cli as cli
  from typer.testing import CliRunner

  observed: dict[str, object] = {}

  class Pipeline:
    def __init__(self, settings: object) -> None:
      observed['model'] = settings.model

    def transcribe(self, *_args: object, **_kwargs: object) -> Path:
      return tmp_path / 'result.txt'

  monkeypatch.setenv('TRANSCRIBER_MODEL', 'base')
  monkeypatch.setattr(cli, 'TranscriptionPipeline', Pipeline)
  result = CliRunner().invoke(
    app,
    ['transcribe', 'audio.mp3', '--model', 'medium'],
  )
  assert result.exit_code == 0
  assert observed['model'] == 'medium'


def test_actual_make_transcribe_does_not_evaluate_make_input(
  tmp_path: Path,
) -> None:
  import json
  import os
  import shutil
  import subprocess

  import pytest

  if os.name == 'nt':
    pytest.skip('Fake executable test uses a POSIX script.')
  make = shutil.which('make')
  if make is None:
    pytest.skip('GNU Make is unavailable.')
  fake_bin = tmp_path / 'bin'
  fake_bin.mkdir()
  capture = tmp_path / 'captured.json'
  fake_poetry = fake_bin / 'poetry'
  fake_poetry.write_text(
    '#!/usr/bin/env python3\n'
    'import json, os\n'
    'payload = {\n'
    "  'input': os.environ.get('TRANSCRIBER_MAKE_INPUT'),\n"
    "  'raw_input_exported': 'INPUT' in os.environ,\n"
    '}\n'
    "with open(os.environ['CAPTURE'], 'w', encoding='utf-8') as stream:\n"
    '  json.dump(payload, stream)\n',
    encoding='utf-8',
  )
  fake_poetry.chmod(0o755)
  env = dict(os.environ)
  env['PATH'] = str(fake_bin) + os.pathsep + env.get('PATH', '')
  env['CAPTURE'] = str(capture)
  marker = tmp_path / 'make-evaluated-input'
  injected = f'$(shell touch {marker})'
  root = Path(__file__).resolve().parents[1]
  completed = subprocess.run(
    [make, '-C', str(root), 'transcribe', f'INPUT={injected}'],
    check=False,
    capture_output=True,
    env=env,
    text=True,
  )
  assert completed.returncode == 0, completed.stderr
  assert not marker.exists()
  result = json.loads(capture.read_text(encoding='utf-8'))
  assert result['input'] == injected
  assert result['raw_input_exported'] is False
