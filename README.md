> **PRIVATE STAGING — not an approved public release.** Start with [PRIVATE_STAGING_README.md](PRIVATE_STAGING_README.md).

# COLLUM 1.0-rc9 — private submission candidate

**Carbon-Oriented Lattice Library for User-Driven Modeling**

A geometry-preparation desktop application for graphene, graphsene, biphenylene and popgraphene. It enumerates fixed-cell substitution orbits with multiplicities, supports seeded removal-only defects, rigid molecular placement and traceable export. It does not calculate energies or relax structures.

## Installation and launch (Python 3.12 with Tk)

- Windows: `Setup_Windows.bat`, then `Start_Windows.bat`.
- Linux: `bash setup_linux.sh`, then `bash start_linux.sh`.
- WSLg: `bash setup_wsl.sh`, then `bash start_wsl.sh`.
- macOS: experimental legacy launchers only; outside v1.0 scope.

These are source-based launchers, not standalone installers. See `README_history_rc6.md` for detailed usage, controls and compatibility paths. Native Windows x64 and Ubuntu 22.04 WSL2 x86-64 source and packaged GUI smoke tests passed on 5 December 2026. Standalone Linux and clean-host installation are not yet verified. Do not treat a CI run as human usability evidence.

## Validation

`python -m pip install -r requirements-validation.txt` then `python run_validation_native.py`.
For native graphical smoke: `python validation/native_smoke.py --out native_evidence` (Linux: real display or xvfb). The CI workflow also records environment, source hashes, regression and smoke logs even on failure. The independent fixed-cell comparison is a separate workflow.

Archived rc7 WSL2 evidence: 75/75 tests; 16/16 Gemmi and spglib comparisons; 43,574 assignments; 3,556/3,556 format checks; automated GUI passed. Archived rc6 scientific evidence: 68 regression tests (WSL2), 48 spglib and 40 ICET comparisons, five fixed-geometry QE SCF tests, three deposited-CIF comparisons. These results apply to the unchanged rc6 scientific source; they are not new measurements of the staging workflow.

## Limitations and rights

Rectangular planar reference geometries, maximum 320 surface sites, documented substitution families and tolerance-dependent geometric equivalence. Graphsene uses a reconstruction, not original relaxed coordinates. No energetic or experimental validation is claimed. License approval and citation metadata are pending. **Private review only; do not publish this folder until rights, third-party notices, authorship and archive metadata are confirmed.** See `LICENSE.proposed.txt`, `THIRD_PARTY_NOTICES.md`, `RELEASE_CHECKLIST.md`.

## rc7 Graphsene-focused extension (private review candidate)
Use the Build panel **GrS / Defect tools** with Graphsene selected. This opens an independent preview/export dialog; the active main workspace and adsorption tools retain the validated rectangular metric. Select pristine primitive (10 sites) or rectangular (20 sites), replication, or a rectangular vacancy catalog. In manual-double mode enter two different one-based parent IDs. S1b literature requires rectangular 2×2; entries 11 and 12 are marked ambiguous (three visible N sites) and not certified as N4. N4 requires four distinct substituent sites, exactly two parent-bond neighbors of each vacancy; max 80 parent sites. Metal insertion is optional (Sc–Zn) at former C positions and is not relaxed. Export gives XYZ/CIF/POSCAR/QE geometry cards and metadata. The advanced removal button opens the original active-project tool. Native Windows and WSL2 source/packaged smoke tests passed; independent usability remains pending. Run `python -m unittest -v test_graphsene_rc7` and `python validation/graphsene_rc7_evidence.py --out new_evidence`.

The new dialog also exports a complete catalog ZIP (all models plus `catalog.json`; clear M1/M2 first). For new evidence run `python validation/graphsene_rc7_evidence.py --out unused_evidence_dir`; for figure output run `python validation/plot_graphsene_rc7.py --out unused_figure_dir`. Source-based launchers only; the previous rc6 data remain historical evidence.

## rc8 Figure Studio candidate

The rc7 model-generation engine and archived scientific evidence are unchanged. This candidate adds an isolated, cancellable publication renderer for the active workspace and dedicated Graphsene models. Independent atom/bond scales, element colors, camera presets, projection, lighting, legends, calibrated orthographic scale bars, reusable JSON appearance presets, and up to four panels are available through Figure Studio. PNG/TIFF export uses 600 dpi metadata. Historical rc8 CI source/packaging tests passed; rc9 must be tested separately. see [FIGURE_RC8_TR.md](FIGURE_RC8_TR.md).

## rc9 release finalization (private)

One application version, explicit historical geometry engine versions, optional source commit identity, portable figure records, and private distribution documentation. No changes to geometry generation or symmetry algorithms. The figure record restores input scene/camera settings and panel layout; exact pixel equality across platforms is not guaranteed. Run `python -m unittest test_figure_rc8 test_rc9_release -v` before the native regression and packaging workflows.
