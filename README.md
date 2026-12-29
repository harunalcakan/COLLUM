# COLLUM

**Carbon-Oriented Lattice Library for User-Driven Modeling**

COLLUM prepares atomistic starting geometries of Graphsene and other two-dimensional carbon allotropes for computational materials research. Its graphical workspace connects lattice construction, structural editing, visualization and export without requiring users to write a structure-generation script.

[![Tests](https://github.com/harunalcakan/COLLUM/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/harunalcakan/COLLUM/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Version:** 1.0.1 · [Releases](https://github.com/harunalcakan/COLLUM/releases) · [Report an issue](https://github.com/harunalcakan/COLLUM/issues)

![COLLUM v1.0 workspace showing a pristine 120-site Graphsene sheet](docs/collum-workspace.png)

*COLLUM v1.0 with a 2 × 3 pristine Graphsene supercell.*

## What COLLUM can do

- Build pristine Graphsene, graphene, biphenylene and popgraphene supercells.
- Enumerate symmetry-distinct B/N substitutions, retain site IDs and report multiplicities.
- Generate graphene-family vacancies and pores; explore Graphsene single/double vacancies and N4 coordination motifs in the dedicated Graphsene workspace.
- Choose reconstructed historical or symmetry-projected Graphsene references in that workspace, preview the pristine primitive cell, and optionally place metals at selected defect sites.
- Position rigid molecular geometries from files, SMILES or PubChem.
- Export periodic XYZ, CIF, POSCAR, PDB and Quantum ESPRESSO geometry cards, plus Gaussian input for finite clusters.
- Save editable projects and prepare publication figures with camera, colors, scale bars, legends, multipanel PNG/TIFF output and render records.

## Installation

COLLUM is a Python desktop application for Windows x64, Ubuntu 22.04/24.04 and WSL2 with WSLg. Python 3.10–3.12 and a graphical desktop are required for source installations. macOS is not supported.

| Platform | Installation |
|---|---|
| Windows x64 | [Python installation](#windows) (no WSL required) |
| Ubuntu / WSL2 | [Isolated installation with pipx](#ubuntu-and-wsl2) |
| Manual source download | [GitHub source ZIP](https://github.com/harunalcakan/COLLUM/archive/refs/heads/main.zip) |

A self-contained Windows executable has been tested in CI and by the developer. Public redistribution of bundled executables is pending a third-party dependency review. See [Releases](https://github.com/harunalcakan/COLLUM/releases) for published downloads. PyPI distribution: https://pypi.org/project/collum/.

### Windows

Install [Python 3.12 for Windows](https://www.python.org/downloads/windows/) with Tcl/Tk enabled and [Git for Windows](https://git-scm.com/download/win). In PowerShell:

```powershell
py -3.12 -m venv "$HOME\collum-env"
& "$HOME\collum-env\Scripts\python.exe" -m pip install "git+https://github.com/harunalcakan/COLLUM.git@main"
& "$HOME\collum-env\Scripts\collum.exe" --version
& "$HOME\collum-env\Scripts\collum.exe"
```

This runs the native Windows Python application, not WSL. To uninstall the application from this environment:

```powershell
& "$HOME\collum-env\Scripts\python.exe" -m pip uninstall collum
```

### Ubuntu and WSL2

Run the following in a Ubuntu terminal (not Windows PowerShell):

```bash
sudo apt update
sudo apt install -y pipx git python3-tk python3-venv libgl1 libegl1 fonts-dejavu-core
pipx ensurepath
pipx install "git+https://github.com/harunalcakan/COLLUM.git@main"
```

Open a new terminal and run:

```bash
collum --version
collum
```

Update a Git-based installation with `pipx install --force "git+https://github.com/harunalcakan/COLLUM.git@main"`, or uninstall with `pipx uninstall collum`.

### Manual source download

Download the source ZIP above, extract it, and open a terminal in the extracted folder containing `pyproject.toml`. With Python 3.10–3.12 and the platform prerequisites installed, activate a dedicated virtual environment and run `python -m pip install .`. Start with `collum` or `python -m collum.cli`. No GitHub account is required.

For reproducible research, prefer an explicitly published release or install a specific full Git commit instead of the moving `main` branch (replace `@main` in the commands with that commit). Record the software version and source commit with your results.

## Quick start

1. Choose a material, repeats and substitution mode, then select **Generate**.
2. Select a catalogue entry or edit individual sites; use the dedicated Graphsene and defect tools for specialized models.
3. Optionally place a molecule or metal. This is a starting configuration, not an adsorption calculation.
4. Export the geometry and its metadata; use **Figure** to prepare an image.
5. Supply calculation settings in the chosen electronic-structure program and optimize as appropriate.

Press **F1** for mouse and keyboard controls.

## Scientific scope

COLLUM is a geometry preparation tool. Neither symmetry equivalence nor a contact-distance screen establishes energetic equivalence, relaxed stability, binding strength or catalytic activity. Exported QE cards require calculation settings and pseudopotentials. The planar rectangular editor is limited to 320 surface sites.

Graphsene coordinates are reconstructed from the published structure and cell metrics (DOI: 10.1038/s41598-024-59756-3). The optional symmetry-projected reference is derived from that reconstruction; neither represents original author-supplied or DFT-relaxed coordinates. The historical reference remains the default for reproducibility. See [third-party notices](THIRD_PARTY_NOTICES.md) for sources.

## Testing and reproducibility

For development and scientific verification (Ubuntu/WSL2):

```bash
git clone https://github.com/harunalcakan/COLLUM.git
cd COLLUM
sudo apt install -y python3-venv python3-tk xvfb xauth libgl1 libegl1 fonts-dejavu-core
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
PYTHONPATH=collum xvfb-run -a python -m unittest discover -s tests -v
```

The CI workflow runs unit tests, independent geometry and export audits, and graphical smoke tests. These are automated tests, not independent human usability studies. See the Actions results for the exact commit.

| Directory | Purpose |
|---|---|
| `collum/` | Application |
| `tests/` | Regression and graphical tests |
| `validation/` | Scientific verification scripts |
| `packaging/` | Native build and dependency-inventory scripts |

## Citation and authors

Harun Nalçakan, Celal Yıldıray Köylü and Müşerref Önal
Ankara University, Faculty of Science, Department of Chemistry.

Please cite the software version or commit used (see [CITATION.cff](CITATION.cff)). Publication DOI details will be added when available.

## License

The COLLUM source code is distributed under the [MIT License](LICENSE). Third-party components and reference data retain their respective terms; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Bundled executable redistribution requires a separate review.
