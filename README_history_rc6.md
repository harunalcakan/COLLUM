# COLLUM 1.0-rc6 — validation candidate

Carbon-Oriented Lattice Library for User-Driven Modeling. Current scientific evidence and remaining gates are in `validation/README.md` and `CHANGELOG_v100rc6.md`. Numerical generation is unchanged. This candidate is not an approved public release. Historical rc5 and earlier notes follow.

# COLLUM 1.0-rc5 — review candidate

Carbon-Oriented Lattice Library for User-Driven Modeling. rc5 changes active GUI branding, catalog provenance fields and CI coverage; numerical generation is unchanged from rc4. The earlier Carbon Studio name, environment paths, project extensions and historical evidence remain for compatibility. This is not an approved public release. See `CHANGELOG_v100rc5.md`.

# Current release candidate: 1.0-rc4

See `CHANGELOG_v100rc4.md` and `README_RC4_TR.md` for the fitted-symmetry update. The prior documentation and evidence files below are retained for historical context; use the v7 companion archive for current publication measurements.

# Carbon Studio 1.0-rc2

Geometry-first desktop workbench for four rectangular planar carbon allotropes: graphene, graphsene, biphenylene and popgraphene. Build → optional Adsorption → Export. This candidate constructs **unrelaxed starting models**, not energies or physical stability predictions. It is prepared for academic review, not yet a public, licensed v1.0 release.

New: six removal-only defect/porosity modes with preview, seeded reproducibility, periodic geometric descriptors and provenance. See [README_RC2_TR.md](README_RC2_TR.md) and [CHANGELOG_v100rc2.md](CHANGELOG_v100rc2.md). The `publication/` directory contains historical rc1 evidence; new rc2 results are in `defect_examples_rc2/` and `audit_rc2/`.

## Quick start
Python 3.12 with Tk is recommended. Extract the archive once. Installation is separate from launch; launch scripts never invoke pip or download dependencies.

| Platform | One-time setup (only if needed) | Normal launch |
|---|---|---|
| WSLg | `bash setup_wsl.sh` | `bash start_wsl.sh` |
| Linux | `bash setup_linux.sh` | `bash start_linux.sh` |
| Windows | `Setup_Windows.bat` | `Start_Windows.bat` |
| macOS | `bash setup_macos.sh` | `bash start_macos.command` |

On WSL, the launcher can reuse the existing v0.18 environment automatically. Otherwise setup creates a shared environment at `~/.local/share/carbon-studio/venv`. On Ubuntu install system Tk/font support if necessary: `sudo apt install python3-tk python3-venv fonts-noto-core fonts-dejavu-core fontconfig`. On Windows/macOS install Python 3.12 with Tk; Windows requires the Python launcher (`py`). `CARBON_VENV` explicitly selects an existing compatible virtual environment. These are source launchers, **not** compiled native installers. Native Windows/macOS and interactive WSLg release-candidate tests remain pending.

## Typical workflow
1. In Build choose a material and repeat counts, then generate. Choose the pristine model or a B, N, BB, NN or BN catalog representative. Use Defect & porosity to preview and apply single/adjacent vacancies, seeded random vacancies, single circular pores, regular or random non-overlapping pore arrays. The generated surface limit is 320 atoms.
2. In Adsorption load a molecule (file/SMILES; PubChem requires network), position or rotate it, apply the changes, and review the geometry screen. This is rigid geometry placement, not adsorption-energy optimization.
3. In Export select extended XYZ, CIF, POSCAR, PDB, QE geometry fragment or Gaussian finite-cluster input as appropriate. Inspect warnings and supply downstream method-specific settings independently. Save project state separately from output files.

Panel toggles hide/show the settings; scroll or resize the panel. Use the View menu for cell, grid and labels. Left-button mode supports rotate, area selection and pan/move; right/middle gestures and Shift-click measurements remain. Ctrl/Cmd+S/O/Z, Ctrl/Cmd+Shift+S, Delete, Esc and F1. Save/Discard/Cancel protects modified projects. Existing project schemas remain readable. Atom order in export can change when the active molecule changes.

## Reproduce article evidence
In the environment used for launch, install `requirements-validation.txt` **once** for the independent validators. Then run:

```bash
python run_validation.py
python benchmark_v017.py
```

`run_validation.py` explicitly fails if validators are missing, rather than reporting skipped checks as passed. For publication examples and figures, run `python publication_examples.py` from this directory (uses the benchmark CSV in `publication/evidence/benchmark.csv`; replace it with a newly generated `benchmark_v017.csv` if repeating measurements). GUI smoke/layout tests: `python smoke_v018.py` and `python test_layout_v018.py` in a graphical environment; on Linux these can run with `xvfb-run -a -s '-screen 0 1600x1000x24'`. Existing screenshots and all measured results are supplied under `publication/` and `ui_v018/`. The reference model provenance is recorded in `material_library.py`, `grs_builder.py` and the example metadata.

## Limitations and release status
Rectangular-cell-compatible symmetry only; reference geometries include reconstructions and rounded coordinates. No independent original relaxed-coordinate validation, no DFT/MD, no chemical bond-order/stability guarantee. Finite H caps cover cut periodic carbon bonds, not internal vacancies or heteroatom edges. See `PUBLICATION_STATUS_TR.md`, `THIRD_PARTY_NOTICES.md` and `LICENSE.proposed.txt`. Before public release, confirm rights holders, license, name, citation metadata and archive URL. No public GitHub repository or Zenodo DOI has been created for this candidate.
