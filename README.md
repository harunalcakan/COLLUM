# COLLUM

**Carbon-Oriented Lattice Library for User-Driven Modeling**

COLLUM is a desktop application for preparing geometries of two-dimensional carbon materials (graphene, graphsene, biphenylene and popgraphene) for atomistic calculations.

## Features

- Build supercells and enumerate symmetry-inequivalent B/N substitutions with their multiplicities
- Create vacancies and pores
- Place rigid molecules loaded from a file, a SMILES string or PubChem
- Export to XYZ, CIF, VASP POSCAR, Quantum ESPRESSO geometry cards, PDB and Gaussian input
- Save projects and produce figures, with metadata for traceability

## Installation

Linux or Windows Subsystem for Linux (WSL2 with WSLg), Python 3.10 or newer.

```bash
sudo apt update && sudo apt install -y pipx git python3-tk libgl1 fonts-dejavu-core
pipx install git+https://github.com/harunalcakan/COLLUM
pipx ensurepath
```

Open a new terminal and run:

```bash
collum
```

To update: `pipx install --force git+https://github.com/harunalcakan/COLLUM`

## Quick start

1. Choose a material, the number of repeats and a doping mode, then click **Generate**.
2. Right-click atoms to edit them, or use **GrS / Defect tools** for vacancies.
3. Optionally add a molecule in **Adsorption**.
4. Choose the formats in **Export**.

Press `F1` in the application for mouse and keyboard controls.

## Scope and limitations

- COLLUM prepares geometries. It does not calculate energies, relax structures or assess stability.
- The main workspace uses rectangular planar cells with at most 320 surface sites.
- Symmetry reduction is geometric and tolerance-dependent. It is not an energy ranking.
- The graphsene geometry is a reconstruction, not the original relaxed coordinates.

## Development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"
PYTHONPATH=collum python -m unittest discover -s tests
```

| Folder | Contents |
|---|---|
| `collum/` | Application source |
| `tests/` | Unit tests and GUI smoke test |
| `validation/` | Independent geometry, symmetry and export checks |

## Authors

Harun Nalçakan, Celal Yıldıray Köylü and Müşerref Önal (Ankara University, Department of Chemistry).

## Citation and license

Citation details will be added with the publication. The license is pending approval by the authors; see `LICENSE.proposed.txt`.
