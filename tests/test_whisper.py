import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

from audio_transcriber.config import Settings
from audio_transcriber.services.whisper import WhisperTranscriber


def test_auto_mode_falls_back_if_lazy_cuda_generation_fails(
  tmp_path: Path, monkeypatch: object
) -> None:
  audio = tmp_path / 'audio.mp3'
  audio.touch()
  calls: list[str] = []

  class Model:
    def __init__(self, _name: str, device: str, **_kwargs: object) -> None:
      calls.append(device)
      self.device = device

    def transcribe(self, *_args: object, **_kwargs: object) -> object:
      def generated() -> object:
        if self.device == 'cuda':
          raise RuntimeError('CUDA runtime failure')
        yield SimpleNamespace(start=0.0, end=1.0, text='CPU works')
      return generated(), SimpleNamespace(language='en')

  module = ModuleType('faster_whisper')
  module.WhisperModel = Model
  sys.modules['faster_whisper'] = module
  counter = ModuleType('ctranslate2')
  counter.get_supported_compute_types = lambda _device: {'float16'}
  counter.get_cuda_device_count = lambda: 1
  sys.modules['ctranslate2'] = counter
  transcriber = WhisperTranscriber(Settings(model_cache=tmp_path))
  segments, language = transcriber.transcribe(audio)
  assert calls == ['cuda', 'cpu']
  assert segments[0].text == 'CPU works'
  assert language == 'en'


def test_explicit_cuda_failure_never_retries_on_cpu(
  tmp_path: Path,
  monkeypatch: object,
) -> None:
  import pytest

  from audio_transcriber.services.whisper import WhisperError

  audio = tmp_path / 'audio.mp3'
  audio.touch()
  calls: list[str] = []

  class Model:
    def __init__(self, _name: str, device: str, **_kwargs: object) -> None:
      calls.append(device)
      raise RuntimeError('CUDA initialization failed')

  module = ModuleType('faster_whisper')
  module.WhisperModel = Model
  monkeypatch.setitem(sys.modules, 'faster_whisper', module)
  transcriber = WhisperTranscriber(
    Settings(device='cuda', model_cache=tmp_path)
  )
  with pytest.raises(WhisperError, match='CUDA initialization failed'):
    transcriber.transcribe(audio)
  assert calls == ['cuda']
