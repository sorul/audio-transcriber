'''Application configuration loaded from CLI, environment, dotenv, defaults.'''

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Device = Literal['auto', 'cpu', 'cuda']
OutputFormat = Literal['txt', 'srt']


class Settings(BaseSettings):
  '''Runtime settings; explicit CLI values override these defaults.'''

  model_config = SettingsConfigDict(
    env_prefix='TRANSCRIBER_',
    env_file='.env',
    env_file_encoding='utf-8',
    extra='ignore',
  )

  language: str = 'auto'
  model: str = 'small'
  device: Device = 'auto'
  compute_type: str = 'auto'
  output_dir: Path = Path('./transcriptions')
  vad_filter: bool = True
  log_level: str = 'INFO'
  model_cache: Path = Path.home() / '.cache' / 'audio-transcriber'

  @field_validator('model')
  @classmethod
  def validate_model(cls, value: str) -> str:
    '''Reject model names outside supported Faster Whisper choices.'''

    supported = {
      'tiny', 'base', 'small', 'medium', 'large-v3', 'turbo',
    }
    if value not in supported:
      raise ValueError(
        f'Model must be one of: {", ".join(sorted(supported))}'
      )
    return value

  @field_validator('output_dir', 'model_cache', mode='before')
  @classmethod
  def expand_user_paths(cls, value: Path | str) -> Path:
    '''Expand home-directory shorthand in configured paths.'''

    return Path(value).expanduser()

  @field_validator('language')
  @classmethod
  def normalize_language(cls, value: str) -> str:
    '''Normalize language detection aliases to the API convention.'''

    return 'auto' if value.casefold() in {'auto', 'detect'} else value
