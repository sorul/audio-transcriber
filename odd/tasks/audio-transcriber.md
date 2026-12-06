# Audio Transcriber

## Objective and scope
Implement the specified local audio and YouTube captions-first transcriber,
with Faster Whisper fallback, safe TXT/SRT output, Poetry, Make, automated tests,
and Spanish functional documentation. No paid APIs, GUI, Ruff, or unrelated
features. Code, comments, and CLI strings are English; Python uses 2-space
indentation and single-quoted strings/docstrings.

## Tasks
- [x] T1: Implement typed configuration, source validation, caption/download/
  Whisper adapters, orchestration, and export with mocked behavior tests.
- [x] T2: Expose Typer CLI and safe cross-platform Make commands, with tests.
- [x] T3: Resolve Poetry dependencies and lock; provide Spanish README and
  configuration examples; run make check and independent verification.

## Routing and checks
One bounded writer implemented the multi-file feature. First RED attempt was
blocked before implementation because pytest was unavailable (`pytest -q` exited
127). After public package access was approved, Poetry resolved and installed the
dependencies and all checks ran successfully.

Observed checks:
- `/home/crv/.local/bin/poetry lock --no-interaction` — passed; generated
  `poetry.lock`.
- `/home/crv/.local/bin/poetry install --no-interaction` — passed; installed 56
  packages and the current project.
- `/home/crv/.local/bin/poetry run make check` — passed: Flake8, strict mypy
  (16 source files), and pytest (27 passed).
- `/home/crv/.local/bin/poetry run transcriber --help` — passed; showed
  `youtube`, `file`, and `transcribe` commands.
- `make help`, `make info`, `make clean`, and
  `/home/crv/.local/bin/poetry check --no-interaction` — passed.
- Independent verifier: `make check` passed (Flake8, strict mypy, 27 tests),
  CLI help and Make help/info/Poetry checks passed, and 14 focused regression
  tests passed. Invalid `--device` returned a clean CLI error (exit 2).
- Actual Make invocation with a fake Poetry executable confirmed that a Make
  expansion payload remains data and is not evaluated. Cleanup tests confirmed
  `.venv`, transcriptions, model/user data, and nested build directories survive.
- `python -m compileall -q src tests` passed; the source/test line-width scan
  found no lines over 80 characters.

Poetry installed its environment at
`/home/crv/.cache/pypoetry/virtualenvs/video-transcription-CVZxelUi-py3.12`
(Python 3.12.8; Poetry 2.3.1). The first escalated install omitted the requested
`POETRY_VIRTUALENVS_PATH=/tmp` and created this environment; the parent verifier
used and confirmed this exact environment. No additional environment was
created.

The project Python constraint is `>=3.11,<3.15`: the currently resolved
`youtube-transcript-api` release declares Python support below 3.15, and Poetry
requires a bounded upper range to resolve that metadata. Lock resolved
Faster Whisper 1.2.1 and CTranslate2 4.8.4. Current Faster Whisper GPU guidance
requires CUDA 12 cuBLAS and cuDNN 9 for CUDA 12; installation references are in
the README.

No real YouTube request, media/model download, GPU/CUDA run, or Windows runtime
was performed. Unit tests mock network/model operations; README documents these
integration requirements and limitations. One parent spot-check of `make check`
remains pending before delivery.

## Delivery
Implementation route: delegated direct, one writer, with functional checks and
independent verification. Forecast was approximately 1500–2200 authored lines;
no code-golf or scope omissions were made. Delivery strategy: ask-on-risk; no
publication or PR authorized. Commit and branch are unavailable because `.git`
is an empty, read-only directory and `git status` reports this is not a Git
repository. No Git recovery, commit, or push was attempted. RDD was globally off;
no review was started or enabled.

## Progress
Initial exploration found only `pyproject.toml`. The application, tests,
configuration, lock, Make workflow, and Spanish README are now implemented and
verified. Context7 official documentation was consulted for
`youtube-transcript-api` transcript list/find/fetch APIs and Faster Whisper
model/transcription behavior. Captions use requested language when configured;
auto mode prefers manual captions before generated ones. Only caption absence
triggers Whisper fallback; provider/network failures remain visible. Faster
Whisper segments are lazy, so CUDA fallback includes segment iteration.

Engram task mirror is current at topic `odd/audio-transcriber/tasks`; memory
writes succeeded without a registered session ID.

## Relevant files
- `pyproject.toml`, `poetry.lock` — dependency constraints, installed CLI,
  development tools, and resolved lock.
- `src/audio_transcriber/` — configuration, domain objects, source adapters,
  pipeline, file safety, CLI, and Make helper modules.
- `tests/` — mocked workflow, safety, error-boundary, CLI, and Make regression
  tests.
- `Makefile`, `.flake8`, `.env.example`, `.gitignore` — automation and project
  configuration.
- `README.md` — Spanish installation, system tools, CUDA, usage, Make, and
  troubleshooting documentation.
- `odd/tasks/audio-transcriber.md` — task status and verification record.

Parent final spot-check: `make check` exited 0; Flake8 and strict mypy
passed, and all 27 tests passed.

Next: optional real-media, CUDA, and Windows integration testing; no other
implementation work remains.
