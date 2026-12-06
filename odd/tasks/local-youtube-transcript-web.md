# Local YouTube Transcript Web App

## Objective
Let the user paste a YouTube URL into a local browser page and read the
transcript, then launch that page from a Linux desktop shortcut without using a
terminal for each video.

## Problem and why
The existing application is a local-first Python CLI. It transcribes YouTube
videos using captions first and local Whisper as fallback, but it exports the
result to a file and requires a terminal command. The user wants a browser-based
workflow and a one-click daily launcher.

## Scope
- Reuse the existing captions-first pipeline and local Whisper fallback.
- Add a local-only web interface to submit YouTube URLs and display transcripts.
- Add a Linux desktop application shortcut/installer so daily launch is a click.
- Document one-time installation and normal use in Spanish.
- No hosted backend, cloud processing, paid API, browser extension, or remote
operation.

## Constraints and decisions
- Python 3.11+, Poetry, Flake8, strict mypy, pytest, and existing project style.
- Keep the service bound to loopback; do not expose the transcription endpoint
  to the network.
- Avoid introducing a web framework dependency unless implementation evidence
  demonstrates the standard library cannot meet the minimal local use case.
- Linux is the target launcher platform because the active workspace is a Linux
  desktop session; other desktop platforms are out of scope for this feature.
- Receipt-driven development is currently globally off; do not enable it.
- Delivery strategy: ask-on-risk. Forecast: approximately 500–900 authored
  changed lines across the feature; adjust from observed work-unit diffs.

## Tasks
- [ ] T1: Add a local transcript web app reusing structured pipeline results,
  with URL validation, local-only HTTP handling, responsive transcript display,
  error/loading states, CLI launch command, and focused regression tests.
- [ ] T2: Add a Linux desktop shortcut installer and Make entrypoint, document
  installation/use, and add focused installer tests.

## Routing and checks
- T1 route: delegated direct, one writer. Trigger: several non-trivial Python,
  UI, and test files need coordinated implementation; prior read-only mapping
  identified the pipeline/CLI integration points.
- T1 checks: observe a failing focused test before implementation, then run
  `poetry run pytest tests/test_web.py tests/test_pipeline.py tests/test_cli.py -q`
  and `make check`.
- T2 route: delegated direct, one writer. Trigger: installer, Make, README, and
  tests form a coordinated multi-file deliverable.
- T2 checks: observe a failing focused test before implementation, then run
  `poetry run pytest tests/test_desktop_shortcut.py -q` and `make check`.
- Existing baseline checks recorded in the prior project task: `make check`
  passed with Flake8, strict mypy, and 27 tests. No real YouTube/model integration
  check is authorized or required.
- Close each task with a Conventional Commit work-unit on this feature branch;
  record the exact commit identity and observed checks below.

## Progress
- [x] Exploration confirmed the pipeline returns structured transcript data
  internally, while its public method exports to disk; no web server or UI exists.
- [x] Verified `git init` created a worktree, but it has no commits and all
  project files are untracked; created the feature branch before implementation.
- [x] T1 implemented the loopback-only web app, structured-result pipeline path,
  `transcriber web` command, transcript display, local-server reuse/stop routes,
  and focused regression tests.
- [ ] T2 implementation and verification.

## Verification evidence and next step
- T1 RED: the first new web tests failed collection because the web service did
  not yet exist; scoped security regression tests also observed HTTP 200 before
  Host/Origin/content-type checks were added.
- T1 focused tests: `poetry run pytest tests/test_web.py tests/test_pipeline.py
  tests/test_cli.py -q` — 18 passed after correction (independent verifier).
- T1 parent spot check: `make check` — passed Flake8, strict mypy, and 36 tests.
- T1 independent verifier: pass after correction. Host, Origin, content type,
  request size, generic errors, loopback binding, and stop behavior were reviewed.
- T1 runtime limitation: socket creation is denied in the standard sandbox, so
  HTTP route/lifecycle tests use an in-process fake server; live browser/socket
  behavior remains unverified. One initial RED attempt tried an unmocked
  YouTube fetch; DNS failed before the request reached YouTube. Subsequent
  verification mocked pipeline/network calls and made no external requests.
- T1 work-unit commit: pending.
- Next step: implement and verify the Linux desktop shortcut installer (T2).

## Relevant files
- `src/audio_transcriber/pipeline.py` — captions-first transcription and file
  export; structured result creation is the UI integration seam.
- `src/audio_transcriber/cli.py` — current Typer command interface.
- `src/audio_transcriber/models.py` — structured transcript result and segments.
- `src/audio_transcriber/config.py` — existing language/model/device settings.
- `tests/test_pipeline.py` — mocked pipeline test seams.
- `Makefile` and `README.md` — project checks and user workflow documentation.
