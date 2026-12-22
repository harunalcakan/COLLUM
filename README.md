# COLLUM v1.0

**Carbon-Oriented Lattice Library for User-Driven Modeling**

COLLUM prepares atomistic starting geometries of Graphsene and other two-dimensional carbon allotropes for computational materials research. Its graphical workspace connects lattice construction, structural editing, visualization and export without requiring users to write a structure-generation script.

## What COLLUM can do

- Build pristine Graphsene, graphene, biphenylene and popgraphene supercells.
- Enumerate symmetry-distinct B/N substitutions, retain site IDs and report multiplicities.
- Generate graphene-family vacancies and pores; explore Graphsene single/double vacancies and N4 coordination motifs in the dedicated Graphsene workspace.
- Choose reconstructed historical or symmetry-projected Graphsene references in that workspace, preview the pristine primitive cell, and optionally place metals at selected defect sites.
- Position rigid molecular geometries from files, SMILES or PubChem.
- Export periodic XYZ, CIF, POSCAR, PDB and Quantum ESPRESSO geometry cards, plus Gaussian input for finite clusters.
- Save editable projects and prepare publication figures with camera, colors, scale bars, legends, multipanel PNG/TIFF output and render records.

## Installation

Target platforms: Ubuntu 22.04 and 24.04 (including WSL2 with WSLg). A graphical session is required. Native Windows x64 is tested with a separately packaged executable. Windows and WSL graphical operation has also been checked by the developer; performance may vary with hardware and graphics drivers. macOS is not supported. Use Python 3.10–3.12.

**Version 1.0.0 is prepared for private evaluation.** Public distribution and its license are pending approval. When it is confirmed, users can install from the tagged release using pipx. For authorized evaluation of the current source:

```bash
sudo apt update
sudo apt install -y pipx git gh python3-tk libgl1 libegl1 fonts-dejavu-core
gh auth login
gh auth setup-git
pipx install git+https://github.com/harunalcakan/COLLUM@main
pipx ensurepath
```

Open a new terminal and run `collum`. For WSL, run these commands in the Ubuntu terminal, not PowerShell. To update an authorized Git-based install: `pipx install --force git+https://github.com/harunalcakan/COLLUM@main`. Record the commit used for reproducible work. Run `collum --version` to verify the installation. PyPI publication is not yet authorized.

### Windows (authorized evaluation)

A native Windows x64 package is built in the private GitHub workflow. Extract the entire ZIP and launch `COLLUM.exe`; no WSL installation is required. Do not move the EXE away from its companion files. The package is for authorized testing until licensing and redistribution review are complete.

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

For development or authorized evaluation:

```bash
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

## Citation and authors

Harun Nalçakan, Celal Yıldıray Köylü and Müşerref Önal
Ankara University, Faculty of Science, Department of Chemistry.

Please cite the software version or commit used (see [CITATION.cff](CITATION.cff)). Publication DOI details will be added when available.

## License

The proposed MIT license is not yet adopted. Public visibility on GitHub does not itself grant an open-source license. The authors must confirm rights and third-party terms before a final release or PyPI publication. See [LICENSE.proposed.txt](LICENSE.proposed.txt).
