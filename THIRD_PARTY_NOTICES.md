# Dependency and source provenance review (pre-release)

This is an initial review, not legal clearance. The package distributes Python source, and examples, not third-party binary wheels or font files. The dependencies are installed separately by pip. The proposed project license applies only to code the rights holders can license; third-party works retain their terms.

| Dependency | Indicative upstream licensing (verify installed version) | Upstream source |
|---|---|---|
| Python / Tk | PSF and Tcl/Tk licenses; OS-provided runtime | https://www.python.org/psf/license/ ; https://www.tcl.tk/software/tcltk/license.html |
| NumPy | BSD-3-Clause; wheels contain additional notices | https://numpy.org/doc/stable/license.html |
| SciPy | BSD-3-Clause; wheels contain additional notices | https://github.com/scipy/scipy/blob/main/LICENSE.txt |
| Matplotlib | PSF-based Matplotlib license and bundled component notices | https://matplotlib.org/stable/project/license.html |
| VTK | BSD-style; component notices | https://vtk.org/ |
| Pillow | MIT-CMU  | https://github.com/python-pillow/Pillow/blob/main/LICENSE |
| RDKit | BSD-3-Clause | https://github.com/rdkit/rdkit/blob/master/license.txt |
| ASE | LGPL-2.1-or-later; verify selected version | https://gitlab.com/ase/ase |
| spglib | BSD-3-Clause; validation only, verify selected version | https://github.com/spglib/spglib |
| Gemmi | MPL-2.0 ; validation only | https://github.com/project-gemmi/gemmi |

Exact dependency versions depend on the environment; retain the CI environment records and dependency metadata with each tested release. Before redistributing a bundled executable, inspect licenses/notices for all direct/transitive components actually shipped, including native libraries, Python runtime and packaging tools. Do not infer binary redistributability from this table alone.

## Materials and examples
- Graphene: ideal 1.42 Å geometry; general literature review DOI 10.1080/14686996.2018.1494493.
- Graphsene: reconstructed and symmetrized from Fig. 1b and lattice constants (DOI 10.1038/s41598-024-59756-3). Not author-provided atomic coordinates.
- Biphenylene: reconstructed from cell and bond parameters (DOI 10.3390/molecules28104178); original experimental work DOI 10.1126/science.abg4509.
- Popgraphene: expanded from rounded published corrected coordinates DOI 10.1039/C8TA90070A; original DOI 10.1039/C8TA00438B.
- 5-fluorouracil: supplied local geometry file, rigidly transformed; file is retained in `collum/examples/5_fluorouracil.xyz`. Confirm its creation/provenance before external redistribution. No paper image is reproduced in the new article figures; plots are generated from COLLUM coordinates.

Confirm publication/data licenses and any required attribution or permission before external release. Keep separate project and data provenance; do not claim the original authors endorsed this project.


The repository contains no pseudopotential bundle or electronic-structure executable. Check individual terms before distributing such components.
