# Release and reproducibility

COLLUM 1.0.0 is the manuscript software version. Documentation and build changes do not change its geometry algorithms. Future functional changes should receive a new version.

- Run the complete GitHub Actions workflow before publishing a release. It checks Ubuntu 22.04/24.04 and native Windows, including the frozen GUI smoke test.
- Archive the exact tested commit, source distribution, wheel and their checksums. Keep the version tag fixed once published. Do not replace released assets silently; publish a new version for substantive changes.
- The source/wheel are Python distributions; dependencies are installed separately. The frozen Windows executable includes dependencies and must not be distributed until its actual bundled contents and terms have been reviewed. The public CI workflow builds and tests it but does not upload the executable.
- PyPI publication is separately gated by the package metadata and is not automated.
- Do not publish an unverified manuscript DOI. Update the citation metadata after publication or assignment of an archival software DOI.
