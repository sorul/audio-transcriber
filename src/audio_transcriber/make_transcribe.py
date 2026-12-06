'''Build a safe argv for Make-driven CLI invocation.'''

import os
import shlex
import subprocess
import sys


def main() -> int:
  source = os.environ.get('TRANSCRIBER_MAKE_INPUT', '')
  if not source:
    print(
      'Set INPUT, for example: make transcribe INPUT=audio.mp3',
      file=sys.stderr,
    )
    return 2
  args = [sys.executable, '-m', 'audio_transcriber.cli', 'transcribe', source]
  for name, option in (
    ('MODEL', '--model'), ('DEVICE', '--device'),
    ('LANGUAGE', '--language'), ('OUTPUT', '--output'),
    ('FORMAT', '--format'),
    ('COMPUTE_TYPE', '--compute-type'),
  ):
    value = os.environ.get(f'TRANSCRIBER_MAKE_{name}', '')
    if value:
      args.extend([option, value])
  force = os.environ.get('TRANSCRIBER_MAKE_FORCE', '').lower()
  if force in {'1', 'true', 'yes', 'on'}:
    args.append('--force-whisper')
  extra = os.environ.get('TRANSCRIBER_MAKE_ARGS', '')
  args.extend(shlex.split(extra, posix=True))
  return subprocess.run(args, check=False).returncode


if __name__ == '__main__':
  raise SystemExit(main())
