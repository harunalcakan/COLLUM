# COLLUM 1.0-rc9 — private evaluation package

Carbon-Oriented Lattice Library for User-Driven Modeling

**Private release candidate; NOT approved for public redistribution.** The proposed project license is not an operative license. The dependency inventory and collected notices are preliminary build-environment evidence, not a comprehensive inventory of binary contents or clearance for redistribution.

## Run
- Windows x64: extract the entire ZIP; open COLLUM.exe inside the COLLUM directory. Keep its accompanying files.
- Linux x86-64: extract the tar.gz on a Linux filesystem (e.g. under the WSL home directory), preserve permissions, and run ./COLLUM/COLLUM from the extracted directory. A functioning graphical display and compatible system OpenGL libraries are required; WSL requires WSLg or a configured graphical display.
- Do not mix files from different builds. Verify the archive SHA-256 against the supplied checksum before extracting. macOS is outside the validated scope.

## Scientific scope
Geometry preparation only. No energy, relaxation, stability or experimental predictions. Graphsene is reconstructed from published figures and cell parameters, not author-supplied atomic coordinates. Rectangular editing and catalog enumeration use fixed parent cells; primitive Graphsene is for preview/export. Intrinsic twelve-membered rings are not vacancies.

## Figure Studio
The Figure Studio exports PNG/TIFF images with a companion .figure.json file. Keep both. Load the record in Figure Studio and use Preview panels or Export panels; the record stores display coordinates, input camera, settings and panel layout, not a simulation cell or a project. Hardware, renderer and font differences can affect raster pixels. The image hash identifies the particular original output. No geometry is changed by figure settings.

BUILD_IDENTITY.json identifies the source checkout if clean identity was available. THIRD_PARTY_NOTICES.md documents preliminary dependency and data review. The build_dependency_notices folder contains installed build-environment metadata and available notice files; it is not an exact binary SBOM.
