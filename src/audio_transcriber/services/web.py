'''Loopback-only browser interface for local transcript reading.'''

from http import HTTPStatus
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from pathlib import Path
from typing import cast
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

from audio_transcriber.config import Settings
from audio_transcriber.pipeline import TranscriptionPipeline
from audio_transcriber.utils.files import OutputExistsError, export_result
from audio_transcriber.youtube import extract_video_id

logger = logging.getLogger(__name__)
_HOST = '127.0.0.1'
_PORT = 8765
_APP_ID = 'audio-transcriber-local-web-v1'
_MAX_BODY = 16_384


def read_index() -> str:
  '''Read the packaged browser interface.'''

  path = Path(__file__).parent.parent / 'static' / 'index.html'
  return path.read_text(encoding='utf-8')


def create_server(
  settings: Settings, host: str = _HOST, port: int = _PORT
) -> ThreadingHTTPServer:
  '''Create the HTTP server, refusing non-loopback bind addresses.'''

  if host != _HOST:
    raise ValueError('The transcript app can only bind to 127.0.0.1.')

  class Handler(BaseHTTPRequestHandler):
    server_version = 'LocalTranscript/1.0'

    def do_GET(self) -> None:
      if not self._valid_host():
        self._json(
          HTTPStatus.BAD_REQUEST, {'error': 'Solicitud local no válida.'}
        )
        return
      if self.path == '/':
        self._send(HTTPStatus.OK, read_index(), 'text/html; charset=utf-8')
      elif self.path == '/api/status':
        self._json(HTTPStatus.OK, {'app': _APP_ID})
      else:
        self._json(HTTPStatus.NOT_FOUND, {'error': 'Not found.'})

    def do_POST(self) -> None:
      if not self._valid_host():
        self._json(
          HTTPStatus.BAD_REQUEST, {'error': 'Solicitud local no válida.'}
        )
        return
      if self.headers.get('Origin') != self._expected_origin():
        self._json(
          HTTPStatus.FORBIDDEN,
          {'error': 'La solicitud debe originarse en esta aplicación local.'},
        )
        return
      if self.path == '/api/shutdown':
        self._json(HTTPStatus.OK, {'stopping': True})
        self.server.shutdown()
        return
      if self.path != '/api/transcribe':
        self._json(HTTPStatus.NOT_FOUND, {'error': 'Not found.'})
        return
      try:
        if self.headers.get_content_type() != 'application/json':
          raise ValueError('Expected application/json.')
        length = int(self.headers.get('Content-Length', '0'))
        if length <= 0 or length > _MAX_BODY:
          raise ValueError('Invalid request body size.')
        raw_body = self.rfile.read(length)
        if len(raw_body) != length:
          raise ValueError('Incomplete request body.')
        payload = json.loads(raw_body)
        if (
          not isinstance(payload, dict)
          or not isinstance(payload.get('url'), str)
        ):
          raise ValueError('Invalid request payload.')
        url = payload['url'].strip()
        language = payload.get('language', 'es')
        if language not in ('es', 'en'):
          raise ValueError('Unsupported language.')
        extract_video_id(url)
      except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        self._json(
          HTTPStatus.BAD_REQUEST,
          {'error': 'La solicitud no es válida o el enlace no es compatible.'},
        )
        return
      try:
        request_settings = settings.model_copy(update={'language': language})
        result = TranscriptionPipeline(request_settings).transcribe_result(url)
        for number in range(1, 1001):
          candidate = result if number == 1 else replace(
            result, title=f'{number} - {result.title}'
          )
          try:
            export_result(candidate, settings.output_dir)
            break
          except OutputExistsError:
            if number == 1000:
              raise
      except (ValueError, OSError, RuntimeError):
        logger.exception('Web transcription failed.')
        self._json(
          HTTPStatus.UNPROCESSABLE_ENTITY,
          {
            'error': (
              'No se pudo obtener la transcripción. Revisá el enlace e '
              'intentá nuevamente.'
            )
          },
        )
        return
      self._json(
        HTTPStatus.OK,
        {
          'title': result.title,
          'text': result.text,
          'method': result.method.value,
          'language': result.language,
        },
      )

    def log_message(self, format: str, *args: object) -> None:
      logger.debug(format, *args)

    def _expected_origin(self) -> str:
      address = cast(tuple[str, int], self.server.server_address)
      port = address[1]
      return f'http://{_HOST}:{port}'

    def _valid_host(self) -> bool:
      expected_host = self._expected_origin().removeprefix('http://')
      return self.headers.get('Host') == expected_host

    def _json(self, status: HTTPStatus, value: object) -> None:
      self._send(
        status, json.dumps(value, ensure_ascii=False),
        'application/json; charset=utf-8',
      )

    def _send(self, status: HTTPStatus, body: str, content_type: str) -> None:
      encoded = body.encode('utf-8')
      self.send_response(status)
      self.send_header('Content-Type', content_type)
      self.send_header('Content-Length', str(len(encoded)))
      self.send_header('Cache-Control', 'no-store')
      self.send_header('X-Content-Type-Options', 'nosniff')
      self.end_headers()
      self.wfile.write(encoded)

  return ThreadingHTTPServer((_HOST, port), Handler)


def _existing_server_url() -> str | None:
  '''Return the app URL only when its local health identity matches.'''

  try:
    with urlopen(f'http://{_HOST}:{_PORT}/api/status', timeout=0.5) as response:
      data = json.loads(response.read(256))
    if isinstance(data, dict) and data.get('app') == _APP_ID:
      return f'http://{_HOST}:{_PORT}/'
  except (OSError, URLError, ValueError, json.JSONDecodeError):
    return None
  return None


def start_web_app(settings: Settings) -> None:
  '''Open the app in a browser and serve until its stop control is used.'''

  existing = _existing_server_url()
  if existing is not None:
    webbrowser.open(existing)
    return
  try:
    server = create_server(settings)
  except OSError as exc:
    raise RuntimeError(
      f'Could not start the local web app on {_HOST}:{_PORT}.'
    ) from exc
  url = f'http://{_HOST}:{_PORT}/'
  webbrowser.open(url)
  logger.info('Serving local transcript app at %s', url)
  try:
    server.serve_forever()
  except KeyboardInterrupt:
    logger.info('Stopping local transcript app.')
  finally:
    server.server_close()
