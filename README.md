# Audio Transcriber 🎥🎤

**Paste a YouTube link and get its transcript in your browser.**

Audio Transcriber combines a local web interface with a command-line tool for
transcribing YouTube videos and audio files. It first looks for existing captions;
if none are available in the requested language, it downloads the audio and uses
Faster Whisper on your computer. No paid transcription API is required.

> Whisper transcription runs locally. Fetching captions or downloading audio
> and models requires an internet connection.

### What can you do?

- **Paste and transcribe:** enter a URL in the local web interface.
- **Choose a language:** select Spanish or English in the web interface.
- **Save and copy:** get a TXT file and copy its text with one click.
- **Work with audio:** use the CLI with local audio files and export TXT or SRT.
- **Use your hardware:** run on CPU or configure a compatible CUDA GPU.

## Quick start

With Python, Poetry, Make, and FFmpeg installed, run the following from the
project directory:

```bash
poetry install
cp .env.example .env
make web
```

Open **http://127.0.0.1:8765/** if your browser does not open automatically.
Paste a link, choose a language, and click **Obtener transcripción**. By default,
the file is saved in `transcriptions/` inside the project directory.

## Requirements and installation

- Python 3.11 or later (the current lock supports up to Python 3.14 because
  `youtube-transcript-api` declares support for `<3.15`).
- [Poetry 2.x](https://python-poetry.org/docs/#installation) for managing the
  project environment and dependencies.
- GNU Make, needed only for the convenience commands. On Debian/Ubuntu, run
  `sudo apt-get install make`; on macOS, use `brew install make`. On Windows 11,
  install [MSYS2](https://www.msys2.org/) and run `pacman -S make` in its
  terminal, or use WSL.
- FFmpeg available in `PATH`. On Debian/Ubuntu, run `sudo apt-get install ffmpeg`;
  on macOS, use `brew install ffmpeg`. On Windows, use the official
  [FFmpeg downloads page](https://ffmpeg.org/download.html), which links to
  third-party builds, and add its `bin` folder to `PATH`. Verify the
  installation with `ffmpeg -version`.

Follow the [official installation guide](https://python-poetry.org/docs/#installation)
for Poetry. After installing the system tools, run from the project directory:

```bash
poetry install
cp .env.example .env
poetry run transcriber --help
```

On Windows, copy `.env.example` manually as `.env` if `cp` is unavailable.
Models are downloaded on demand and stored in the local Hugging Face/Faster
Whisper cache; the application does not remove them.

## Web interface

Run `make web` from the project directory. If the browser does not open
automatically, visit `http://127.0.0.1:8765/`. The page lets you choose Spanish
or English, save the transcript, and copy it. Use **Detener servidor** to stop
the local server.

### Windows shortcut with WSL2

1. In a WSL terminal, go to the project directory and run `pwd` to get its path
   and `poetry env info --executable` to get the environment's Python path.
2. On the Windows desktop, right-click and select **New → Shortcut**.
3. In the location field, enter the following destination, replacing both paths
   with the values from step 1:

   ```text
   wsl.exe --cd /path/to/project /path/to/environment/python -m audio_transcriber.cli web
   ```

4. Click **Next**, enter a name, and finish creating the shortcut.
5. Double-click the shortcut. If the browser does not open automatically,
   visit `http://127.0.0.1:8765/`.

The command uses the default WSL distribution. If you move the project or
recreate the Poetry environment, update the paths in the shortcut's
**Properties**. Enclose paths containing spaces in double quotes.

## CLI usage

```bash
poetry run transcriber youtube 'https://www.youtube.com/watch?v=VIDEO_ID'
poetry run transcriber youtube 'https://youtu.be/VIDEO_ID' --language es --output ./transcriptions
poetry run transcriber file audio.mp3 --model medium --device cuda
poetry run transcriber transcribe audio.mp3 --format srt --overwrite
poetry run transcriber youtube 'https://youtu.be/VIDEO_ID' --force-whisper
```

`transcribe` automatically detects whether the input is a URL or a file. The
main options are `--language` (defaults to `auto`), `--model`, `--device`
(`auto`, `cpu`, or `cuda`), `--compute-type`, `--output`, `--format` (`txt` or
`srt`), `--force-whisper`, `--overwrite`, and `--verbose`. YouTube captions
retain their original timestamps. SRT is written only when genuine timestamps
are available; timestamps are never invented.

## Make

```bash
make help
make install
make web
make transcribe INPUT='https://youtu.be/VIDEO_ID'
make transcribe INPUT='audio.mp3' MODEL=medium DEVICE=cuda
make transcribe INPUT='audio.mp3' ARGS='--verbose --format srt'
make test
make lint
make typecheck
make check
make info
make clean
```

To obtain Spanish captions and replace an existing transcript:

```bash
make transcribe INPUT='https://www.youtube.com/watch?v=9y9VDeFzyTE' ARGS='--language es --overwrite'
```

Make passes the input as environment data to a Python helper instead of
interpolating it into a shell command. `ARGS` is split using `shlex` rules and
passed as process arguments. `clean` removes only Python caches, coverage data,
and build output; it does not delete transcripts, models, `.env`, or virtual
environments.

## Configuration

Explicit CLI options take precedence, followed by environment variables, `.env`,
and default values.

| Variable | Default | Description |
|---|---|---|
| `TRANSCRIBER_LANGUAGE` | `auto` | CLI language; `auto` selects the first available manual caption |
| `TRANSCRIBER_MODEL` | `small` | `tiny`, `base`, `small`, `medium`, `large-v3`, or `turbo` |
| `TRANSCRIBER_DEVICE` | `auto` | `auto`, `cpu`, or `cuda` |
| `TRANSCRIBER_COMPUTE_TYPE` | `auto` | Device-compatible precision |
| `TRANSCRIBER_OUTPUT_DIR` | `./transcriptions` | Output directory |
| `TRANSCRIBER_VAD_FILTER` | `true` | Voice activity detection filter |
| `TRANSCRIBER_LOG_LEVEL` | `INFO` | Logging level |
| `TRANSCRIBER_MODEL_CACHE` | local cache | Model cache directory |

The current Poetry resolution uses Faster Whisper 1.2.1 and CTranslate2 4.8.4.
According to the [official Faster Whisper documentation](https://github.com/SYSTRAN/faster-whisper#requirements),
GPU use requires cuBLAS for CUDA 12 and cuDNN 9 for CUDA 12; CPU acceleration
does not require NVIDIA libraries. Consult the vendor guides to
[install CUDA on Linux](https://docs.nvidia.com/cuda/cuda-installation-guide-linux/),
[install cuDNN](https://docs.nvidia.com/deeplearning/cudnn/installation/), and
confirm driver and GPU compatibility. The exact driver version depends on the
system and hardware; this application does not install drivers or CUDA.

In `auto` mode, the application checks whether CTranslate2 recognizes CUDA
compute types. If CUDA is unavailable, it uses CPU and logs the reason. If CUDA
fails, including during lazy segment evaluation, it retries on CPU. An explicit
`--device cuda` fails visibly without silently falling back. `auto` selects
`float16` on CUDA and `int8` on CPU unless `compute_type` is configured.

## Captions and Whisper

Existing captions are usually faster and do not require loading a model, though
they can contain errors or may not exist in the requested language.
`--force-whisper` ignores captions and performs a new transcription. Whisper
transcription runs locally; Faster Whisper downloads models explicitly the first
time they are requested.

Output filenames are sanitized for Windows and POSIX. Existing files are not
overwritten unless `--overwrite` is specified in the CLI. In the web interface,
if a name already exists, another file is saved with a numeric prefix. Temporary
YouTube audio downloads are removed even if transcription fails.

## Troubleshooting

- **FFmpeg not found:** install FFmpeg and confirm that `ffmpeg` works in the
  same terminal.
- **YouTube blocks the request:** verify legitimate access from your network;
  connection errors and restrictions are not hidden or treated as missing
  captions.
- **Incompatible CUDA/cuDNN:** use `--device cpu` or install versions compatible
  with Faster Whisper/CTranslate2. Fallbacks are logged in `auto` mode.
- **Insufficient GPU memory:** try `--model small` or `--device cpu`.
- **Output already exists:** choose another directory or deliberately add
  `--overwrite`.
