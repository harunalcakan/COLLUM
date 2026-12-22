# COLLUM

**Carbon-Oriented Lattice Library for User-Driven Modeling**: a desktop application that prepares geometries for graphene, graphsene, biphenylene and popgraphene. It enumerates fixed-cell substitution orbits with multiplicities and supports seeded vacancy defects, rigid molecular placement and traceable export. It does not calculate energies or relax structures.

## Install (Linux and WSL2)

```bash
sudo apt update && sudo apt install -y pipx python3-tk libgl1 fonts-dejavu-core
pipx install collum
collum
```

Inside a virtual environment or conda environment, `pip install collum` also works. A graphical display is required (WSLg or a Linux desktop).
