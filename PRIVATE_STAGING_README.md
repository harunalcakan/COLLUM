# COLLUM 1.0-rc7 — PRIVATE staging, not a release
Scientific source: all 78 previously WSL-audited Python files retained byte-for-byte (see RC7_AUDITED_PYTHON_SHA256.json). New code is only test orchestration and packaging. The source tree is not licensed for public distribution yet. Do not make this repo public or push private evidence archives. The test fixtures are retained for private validation; confirm their provenance and redistribution rights.
 
## Native source
Windows: Python 3.12 x64 with Tk and py launcher. Setup_Windows.bat then Start_Windows.bat. Validate using PowerShell: powershell -NoProfile -ExecutionPolicy Bypass -File .\Validate_Windows.ps1.
Linux: Python 3.12 with Tk, venv, graphics drivers and scalable fonts; bash setup_linux.sh then bash start_linux.sh.
macOS: legacy source launchers only; outside v1.0 scope.
Install deliberately; launch does not install. CARBON_VENV remains an optional legacy env override. Native Windows and WSL2 automated source/packaging evidence is archived privately. Windows validation allows only the one documented POSIX mock skip, never other skips; if successful, report 74 passes and 1 platform-specific skip, not 75 native passes.
 
## CI
Create a PRIVATE repository after author/source access approval. Add the contents of this directory as the repo root, including .github. Run Cross-platform regression and graphical smoke. Save all artifacts and runner OS/architecture. A runner smoke is not an independent user test. Native Windows physical desktop still preferable. If a runner lacks GUI access, report that failure. 
 
## Build trial (not a shipped executable)
Run Private native packaging trial manually only after dependency/source distribution review within the private team. Each runner builds its own onedir application; it must pass bundled GUI smoke before generating an archive. Windows result contains COLLUM.exe and support files; Linux produces an architecture/runner-specific binary folder, not a universal Linux installer. Extract the whole archive. Windows ZIP contains the whole application directory. No signed installer; Windows x64 and Linux x86-64 WSL2 packages have passed smoke tests on the development computer. Native GitHub runner builds have not yet been executed. The included dependency notice inventory is preliminary; reconcile actual bundled binaries and all license/source obligations before any distribution. Never bypass OS security warnings.
 
## License
LICENSE.proposed.txt and CITATION.cff.example are drafts. Confirm ownership, project license, fixture provenance, software/third-party notices, DOI and metadata. Do not rename drafts or release until approved.
