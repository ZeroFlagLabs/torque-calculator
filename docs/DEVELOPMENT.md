# Development

Windows, Python 3.13.16, PySide6 6.12.0. Create a .venv and install requirements-build.txt. Run tools/run_app.bat or .venv/Scripts/python.exe src/main.py. The main window is programmatic Qt; Settings uses a Designer UI file. Calculation engine, UI integration, inspector and report rendering are separate modules.

Run each tests/test_*.py in a normal Windows desktop session (not headless). test_engineering.py runs independent numerical checks without a GUI. Desktop tests write screenshots to the ignored docs/private/consolidated-checks directory. Run the extracted executable with --self-test --self-test-output <absolute JSON path> for frozen functional checks, optionally adding --live-update-test for a live GitHub update check.

Build with .venv/Scripts/python.exe tools/Build-OneFile-Portable.py --output releases/v2.0.0. The builder verifies archive contents and creates a ZIP and SHA-256 sidecar. The build environment must contain compatible Qt/PySide6 libraries. See third-party notices and LGPL rebuild instructions.

Private reference publications and private engineering records are not part of the public source distribution.
