'''Report local runtime tools without shell-specific utilities.'''

import shutil
import subprocess
import sys


def main() -> int:
  print(sys.version.split()[0])
  executable = shutil.which('poetry')
  if executable:
    subprocess.run([executable, '--version'], check=False)
  ffmpeg = shutil.which('ffmpeg')
  if ffmpeg:
    result = subprocess.run(
      [ffmpeg, '-version'], check=False, capture_output=True, text=True
    )
    version = (
      result.stdout.splitlines()[0]
      if result.stdout else 'FFmpeg found'
    )
    print(version)
  else:
    print('FFmpeg not found')
  return 0


if __name__ == '__main__':
  raise SystemExit(main())
