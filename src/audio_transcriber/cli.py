'''Typer command-line interface for local transcription.'''

import logging
from pathlib import Path
from typing import Optional

import typer

from audio_transcriber.config import Device, OutputFormat, Settings
from audio_transcriber.pipeline import TranscriptionPipeline
from audio_transcriber.services.web import start_web_app

app = typer.Typer(help='Transcribe YouTube videos and local audio files.')


@app.command()
def web() -> None:
  '''Open the local transcript browser app.'''

  try:
    configured = Settings()
    logging.basicConfig(
      level=configured.log_level.upper(),
      format='%(levelname)s: %(message)s',
    )
    start_web_app(configured)
  except (ValueError, OSError, RuntimeError) as exc:
    typer.echo(f'Error: {exc}', err=True)
    raise typer.Exit(code=1) from exc


def _run(
  source: str,
  language: Optional[str],
  model: Optional[str],
  device: Optional[Device],
  compute_type: Optional[str],
  output: Optional[Path],
  file_format: Optional[OutputFormat],
  force_whisper: bool,
  overwrite: bool,
  verbose: bool,
) -> None:
  try:
    configured = Settings()
    settings = Settings(
      language=(
        language if language is not None else configured.language
      ),
      model=model if model is not None else configured.model,
      device=device if device is not None else configured.device,
      compute_type=(
        compute_type if compute_type is not None
        else configured.compute_type
      ),
      output_dir=output if output is not None else configured.output_dir,
    )
    logging.basicConfig(
      level=logging.DEBUG if verbose else settings.log_level.upper(),
      format='%(levelname)s: %(message)s',
    )
    target = TranscriptionPipeline(settings).transcribe(
      source,
      force_whisper=force_whisper,
      file_format=file_format or 'txt',
      overwrite=overwrite,
    )
  except (ValueError, FileNotFoundError, OSError, RuntimeError) as exc:
    typer.echo(f'Error: {exc}', err=True)
    raise typer.Exit(code=1) from exc
  typer.echo(f'Transcription saved to {target}')


@app.command()
def youtube(
  url: str = typer.Argument(..., help='YouTube video URL.'),
  language: Optional[str] = typer.Option(None, '--language'),
  model: Optional[str] = typer.Option(None, '--model'),
  device: Optional[Device] = typer.Option(None, '--device'),
  compute_type: Optional[str] = typer.Option(None, '--compute-type'),
  output: Optional[Path] = typer.Option(None, '--output'),
  file_format: Optional[OutputFormat] = typer.Option(None, '--format'),
  force_whisper: bool = typer.Option(False, '--force-whisper'),
  overwrite: bool = typer.Option(False, '--overwrite'),
  verbose: bool = typer.Option(False, '--verbose'),
) -> None:
  '''Transcribe a YouTube video using captions first.'''

  _run(
    url, language, model, device, compute_type, output, file_format,
    force_whisper, overwrite, verbose,
  )


@app.command()
def file(
  path: Path = typer.Argument(..., exists=True, dir_okay=False),
  language: Optional[str] = typer.Option(None, '--language'),
  model: Optional[str] = typer.Option(None, '--model'),
  device: Optional[Device] = typer.Option(None, '--device'),
  compute_type: Optional[str] = typer.Option(None, '--compute-type'),
  output: Optional[Path] = typer.Option(None, '--output'),
  file_format: Optional[OutputFormat] = typer.Option(None, '--format'),
  force_whisper: bool = typer.Option(False, '--force-whisper'),
  overwrite: bool = typer.Option(False, '--overwrite'),
  verbose: bool = typer.Option(False, '--verbose'),
) -> None:
  '''Transcribe a local audio file.'''

  _run(
    str(path), language, model, device, compute_type, output, file_format,
    force_whisper, overwrite, verbose,
  )


@app.command()
def transcribe(
  source: str = typer.Argument(..., help='YouTube URL or local audio path.'),
  language: Optional[str] = typer.Option(None, '--language'),
  model: Optional[str] = typer.Option(None, '--model'),
  device: Optional[Device] = typer.Option(None, '--device'),
  compute_type: Optional[str] = typer.Option(None, '--compute-type'),
  output: Optional[Path] = typer.Option(None, '--output'),
  file_format: Optional[OutputFormat] = typer.Option(None, '--format'),
  force_whisper: bool = typer.Option(False, '--force-whisper'),
  overwrite: bool = typer.Option(False, '--overwrite'),
  verbose: bool = typer.Option(False, '--verbose'),
) -> None:
  '''Auto-detect input type (convenient for Make).'''

  _run(
    source, language, model, device, compute_type, output, file_format,
    force_whisper, overwrite, verbose,
  )


if __name__ == '__main__':
  app()
