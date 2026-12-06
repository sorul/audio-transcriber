from pathlib import Path

from audio_transcriber.make_clean import clean_project


def test_clean_removes_only_known_generated_paths(tmp_path: Path) -> None:
  (tmp_path / 'build').mkdir()
  (tmp_path / '.pytest_cache').mkdir()
  (tmp_path / '.coverage').write_text('coverage', encoding='utf-8')
  (tmp_path / '.venv' / 'lib' / 'build').mkdir(parents=True)
  (tmp_path / 'transcriptions' / '.mypy_cache').mkdir(parents=True)
  cache = tmp_path / 'src' / 'audio' / '__pycache__'
  cache.mkdir(parents=True)
  nested_build = tmp_path / 'src' / 'audio' / 'build'
  nested_build.mkdir()

  clean_project(tmp_path)

  assert not (tmp_path / 'build').exists()
  assert not (tmp_path / '.pytest_cache').exists()
  assert not (tmp_path / '.coverage').exists()
  assert cache.parent.exists()
  assert nested_build.is_dir()
  assert (tmp_path / '.venv' / 'lib' / 'build').is_dir()
  assert (tmp_path / 'transcriptions' / '.mypy_cache').is_dir()
