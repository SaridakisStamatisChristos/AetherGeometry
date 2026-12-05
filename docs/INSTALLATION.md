# Installation and qualification

Run `bash install.sh` (Ubuntu) or `powershell -ExecutionPolicy Bypass -File .\install.ps1` (Windows). Python 3.11 or 3.12 x86-64 is required. The installer prepares a target-specific wheelhouse, checks all dependency SHA-256 values against committed locks, generates schemas in a staging copy, builds the project wheel and installs into a local venv. No administrator permissions are needed for Python installation when an existing supported interpreter is available.

For offline installation, first run `python scripts/prepare_wheelhouse.py` on a connected matching target. Transfer the resulting wheelhouse together with the repository and locks. Run `bash install.sh --offline` or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Offline`. For kernel-only install use `--core` / `-Core` and prepare a core wheelhouse. No package index is accessed in offline mode. FFmpeg and ffprobe are external optional tools; install from a trusted distribution if video is needed.

After installation, run `bash geometry.sh doctor` or `.\geometry.ps1 doctor`. Start `serve --workspace demo --port 0` using the same wrapper. Project data are independent of the venv. Removing the venv does not remove a workspace.

The qualification workflow runs actual native installers, installed-wheel tests from a non-source cwd, live Chromium with non-loopback page requests blocked, video and an actual wheel metadata/notice inventory. Browser route isolation is not OS-wide network isolation. Full qualification remains contingent on all handoff gates, including license authorization and performance evidence.
