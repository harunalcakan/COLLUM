# Dependency and source provenance review (pre-release)

This is an initial review, not legal clearance. Source packages install dependencies separately. Private frozen binary packages contain bundled third-party runtime components, libraries and resources. The proposed project license has not been approved; no public redistribution is authorized by this package. Third-party works retain their own terms.

| Dependency | Expected upstream licensing / current local evidence | Upstream source |
|---|---|---|
| Python / Tk | PSF and Tcl/Tk licenses; OS-provided runtime | https://www.python.org/psf/license/ ; https://www.tcl.tk/software/tcltk/license.html |
| NumPy | BSD-3-Clause; wheels contain additional notices | https://numpy.org/doc/stable/license.html |
| SciPy | BSD-3-Clause; wheels contain additional notices | https://github.com/scipy/scipy/blob/main/LICENSE.txt |
| Matplotlib | PSF-based Matplotlib license and bundled component notices | https://matplotlib.org/stable/project/license.html |
| VTK | BSD-style; component notices | https://vtk.org/ |
| Pillow | MIT-CMU (installed package metadata) | https://github.com/python-pillow/Pillow/blob/main/LICENSE |
| RDKit | BSD-3-Clause | https://github.com/rdkit/rdkit/blob/master/license.txt |
| ASE | LGPL-2.1-or-later; not installed in this development environment, verify selected version | https://gitlab.com/ase/ase |
| spglib | BSD-3-Clause; validation only, not installed here | https://github.com/spglib/spglib |
| Gemmi | MPL-2.0 (installed metadata); validation only | https://github.com/project-gemmi/gemmi |

For each frozen build, see `build_dependency_notices/build_dependency_inventory.json` and the collected distribution metadata notices. These describe the installed environment, not an exact binary SBOM. Historical local evidence may use different versions. Before redistributing a bundled executable, inspect licenses/notices for all direct/transitive components actually shipped, including native libraries, Python runtime and packaging tools. Do not infer binary redistributability from this table alone.

## Materials and examples
- Graphene: ideal 1.42 Å geometry; general literature review DOI 10.1080/14686996.2018.1494493.
- Graphsene: reconstructed and symmetrized from Fig. 1b and lattice constants (DOI 10.1038/s41598-024-59756-3). Not author-provided atomic coordinates.
- Biphenylene: reconstructed from cell and bond parameters (DOI 10.3390/molecules28104178); original experimental work DOI 10.1126/science.abg4509.
- Popgraphene: expanded from rounded published corrected coordinates DOI 10.1039/C8TA90070A; original DOI 10.1039/C8TA00438B.
- 5-fluorouracil: supplied local geometry file, rigidly transformed; source is retained in `examples/5_fluorouracil.xyz`. Confirm its creation/provenance before external redistribution. No paper image is reproduced in the new article figures; plots are generated from COLLUM's coordinates.

Confirm publication/data licenses and any required attribution or permission before external release. Keep separate project and data provenance; do not claim the original authors endorsed this project.

## v14 evidence and publication staging
- The graphsene article is CC BY 4.0 (DOI 10.1038/s41598-024-59756-3); the model is a reconstruction, not author coordinates. Credit and changes must be explicit.
- Deposited CIF comparisons use Girão, Macmillan and Meunier, DOI 10.17632/fs42cypny7.2; retain dataset attribution and confirm terms on release.
- ICET is an external validation dependency; verify its exact version and license before redistribution.
- SSSP pseudopotentials are retained only in the private scientific evidence archive pending review of individual redistribution rights. Public instructions should fetch from the original archive and verify hashes.
- The 5-fluorouracil XYZ header documents RDKit ETKDGv3 seed 42 and MMFF94; exact generation provenance still requires confirmation.
