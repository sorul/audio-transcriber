import os
from pathlib import Path
import subprocess


def test_make_web_invokes_poetry(tmp_path: Path) -> None:
  poetry = tmp_path / 'poetry'
  output = tmp_path / 'args'
  poetry.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$OUTPUT_FILE"\n')
  poetry.chmod(0o755)
  env = {**os.environ, 'PATH': f'{tmp_path}:{os.environ["PATH"]}',
         'OUTPUT_FILE': str(output)}
  result = subprocess.run(
    ['make', 'web'], env=env, capture_output=True, text=True, check=False,
  )
  assert result.returncode == 0
  assert output.read_text().splitlines() == ['run', 'transcriber', 'web']
