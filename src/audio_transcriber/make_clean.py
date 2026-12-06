'''Remove only project-generated caches and build artifacts.'''

import shutil
from pathlib import Path


def clean_project(root: Path) -> None:
  '''Delete known generated paths without traversing user data or links.'''

  for name in ('.pytest_cache', '.mypy_cache', 'build', 'dist'):
    target = root / name
    if target.is_dir() and not target.is_symlink():
      shutil.rmtree(target)
  coverage = root / '.coverage'
  if coverage.is_file() and not coverage.is_symlink():
    coverage.unlink()
  for name in ('src', 'tests'):
    directory = root / name
    if not directory.is_dir() or directory.is_symlink():
      continue
    for cache in directory.rglob('__pycache__'):
      if cache.is_dir() and not cache.is_symlink():
        shutil.rmtree(cache)


def main() -> int:
  clean_project(Path.cwd())
  return 0


if __name__ == '__main__':
  raise SystemExit(main())
