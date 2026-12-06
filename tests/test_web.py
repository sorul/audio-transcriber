from email.message import Message
from io import BytesIO
import json
from pathlib import Path
import pytest

from audio_transcriber.config import Settings
from audio_transcriber.models import (
  TranscriptionMethod,
  TranscriptionResult,
  TranscriptSegment,
)
from audio_transcriber.services import web


class FakeServer:
  def __init__(self, _address: tuple[str, int], handler: type) -> None:
    self.RequestHandlerClass = handler
    self.server_address = ('127.0.0.1', 8765)
    self.server_port = 8765
    self.stopped = False

  def shutdown(self) -> None:
    self.stopped = True


class FakePipeline:
  def __init__(self, _settings: Settings) -> None:
    pass

  def transcribe_result(self, url: str) -> TranscriptionResult:
    return TranscriptionResult(
      'Demo', (TranscriptSegment(0.0, 1.0, 'Text'),),
      TranscriptionMethod.SUBTITLES, 'en', url,
    )


def make_handler(
  monkeypatch: object,
  settings: Settings,
  body: str,
  path: str,
  host: str = '127.0.0.1:8765',
  origin: str | None = 'http://127.0.0.1:8765',
  content_type: str | None = 'application/json',
) -> tuple[object, FakeServer, BytesIO]:
  monkeypatch.setattr(web, 'ThreadingHTTPServer', FakeServer)
  server = web.create_server(settings, port=0)
  handler = server.RequestHandlerClass.__new__(server.RequestHandlerClass)
  output = BytesIO()
  handler.path = path
  handler.headers = Message()
  handler.headers['Content-Length'] = str(len(body.encode('utf-8')))
  handler.headers['Host'] = host
  if origin is not None:
    handler.headers['Origin'] = origin
  if content_type is not None:
    handler.headers['Content-Type'] = content_type
  handler.rfile = BytesIO(body.encode('utf-8'))
  handler.wfile = output
  handler.server = server
  handler.sent_status = None
  handler.send_response = lambda status: setattr(handler, 'sent_status', status)
  handler.send_header = lambda *_args: None
  handler.end_headers = lambda: None
  return handler, server, output


def test_transcribe_endpoint_validates_url_and_returns_structured_result(
  monkeypatch: object, tmp_path: Path,
) -> None:
  observed: list[str] = []

  class Pipeline:
    def __init__(self, _settings: Settings) -> None:
      assert _settings.language == 'en'

    def transcribe_result(self, url: str) -> TranscriptionResult:
      observed.append(url)
      return TranscriptionResult(
        'Demo', (TranscriptSegment(0.0, 1.5, 'Hello'),),
        TranscriptionMethod.SUBTITLES, 'en', url,
      )

  monkeypatch.setattr(web, 'TranscriptionPipeline', Pipeline)
  handler, _server, output = make_handler(
    monkeypatch, Settings(output_dir=tmp_path),
    json.dumps({'url': 'https://youtu.be/abcdefghijk', 'language': 'en'}),
    '/api/transcribe',
  )
  handler.do_POST()
  body = json.loads(output.getvalue())
  assert handler.sent_status == 200
  assert body['title'] == 'Demo'
  assert body['text'] == 'Hello'
  assert (tmp_path / 'Demo.txt').read_text() == 'Hello\n'
  assert body['method'] == 'subtitles'
  assert observed == ['https://youtu.be/abcdefghijk']
  invalid, _server, invalid_output = make_handler(
    monkeypatch, Settings(), json.dumps({'url': 'https://example.com'}),
    '/api/transcribe',
  )
  invalid.do_POST()
  assert invalid.sent_status == 400
  assert json.loads(invalid_output.getvalue())['error']
  assert observed == ['https://youtu.be/abcdefghijk']


def test_interface_offers_language_and_copy() -> None:
  page = web.read_index()
  assert 'value="es"' in page and 'value="en"' in page
  assert 'navigator.clipboard.writeText' in page


def test_existing_long_transcript_is_preserved(
  monkeypatch: object, tmp_path: Path,
) -> None:
  class Pipeline:
    def __init__(self, _settings: Settings) -> None:
      pass

    def transcribe_result(self, url: str) -> TranscriptionResult:
      return TranscriptionResult(
        'x' * 160, (TranscriptSegment(0.0, 1.0, 'New'),),
        TranscriptionMethod.SUBTITLES, 'es', url,
      )

  monkeypatch.setattr(web, 'TranscriptionPipeline', Pipeline)
  existing = tmp_path / (('x' * 160) + '.txt')
  existing.write_text('Original', encoding='utf-8')
  handler, _server, _output = make_handler(
    monkeypatch, Settings(output_dir=tmp_path),
    json.dumps({'url': 'https://youtu.be/abcdefghijk', 'language': 'es'}),
    '/api/transcribe',
  )
  handler.do_POST()
  assert handler.sent_status == 200
  assert existing.read_text(encoding='utf-8') == 'Original'
  assert len(list(tmp_path.glob('*.txt'))) == 2


def test_server_is_loopback_only_and_ui_has_stop_control() -> None:
  assert 'Detener servidor' in web.read_index()
  assert '/api/shutdown' in web.read_index()
  with pytest.raises(ValueError):
    web.create_server(Settings(), host='0.0.0.0', port=0)


def test_shutdown_route_stops_server(monkeypatch: object) -> None:
  handler, server, output = make_handler(
    monkeypatch, Settings(), '', '/api/shutdown',
  )
  handler.do_POST()
  assert json.loads(output.getvalue()) == {'stopping': True}
  assert server.stopped


def test_host_and_origin_are_validated_for_state_changes(
  monkeypatch: object,
) -> None:
  monkeypatch.setattr(web, 'TranscriptionPipeline', FakePipeline)
  cases = [
    ('evil.example:8765', 'http://127.0.0.1:8765', '/api/transcribe'),
    ('127.0.0.1:8765', 'http://evil.example:8765', '/api/transcribe'),
    ('127.0.0.1:8765', None, '/api/transcribe'),
    ('127.0.0.1:8765', None, '/api/shutdown'),
  ]
  for host, origin, path in cases:
    handler, server, output = make_handler(
      monkeypatch, Settings(),
      json.dumps({'url': 'https://youtu.be/abcdefghijk'}),
      path, host=host, origin=origin,
    )
    handler.do_POST()
    assert handler.sent_status in {400, 403}
    assert not server.stopped
    assert json.loads(output.getvalue())['error']


def test_get_rejects_foreign_host(monkeypatch: object) -> None:
  handler, _server, output = make_handler(
    monkeypatch, Settings(), '', '/', host='attacker.example:8765',
  )
  handler.do_GET()
  assert handler.sent_status == 400
  assert json.loads(output.getvalue())['error']


def test_transcribe_requires_json_content_type_and_bounded_valid_body(
  monkeypatch: object,
) -> None:
  monkeypatch.setattr(web, 'TranscriptionPipeline', FakePipeline)
  for body, content_type in [
    (json.dumps({'url': 'https://youtu.be/abcdefghijk'}), 'text/plain'),
    ('{', 'application/json'),
    ('x' * 16_385, 'application/json'),
  ]:
    handler, _server, output = make_handler(
      monkeypatch, Settings(), body, '/api/transcribe',
      content_type=content_type,
    )
    handler.do_POST()
    assert handler.sent_status == 400
    assert json.loads(output.getvalue())['error']


def test_transcription_failure_does_not_expose_backend_details(
  monkeypatch: object,
) -> None:
  class Pipeline:
    def __init__(self, _settings: Settings) -> None:
      pass

    def transcribe_result(self, _url: str) -> TranscriptionResult:
      raise RuntimeError('private backend stack detail')

  monkeypatch.setattr(web, 'TranscriptionPipeline', Pipeline)
  handler, _server, output = make_handler(
    monkeypatch, Settings(),
    json.dumps({'url': 'https://youtu.be/abcdefghijk'}),
    '/api/transcribe',
  )
  handler.do_POST()
  body = json.loads(output.getvalue())
  assert handler.sent_status == 422
  assert body['error'] == (
    'No se pudo obtener la transcripción. Revisá el enlace e '
    'intentá nuevamente.'
  )
  assert 'private backend stack detail' not in output.getvalue().decode('utf-8')
