# COLLUM rc6 validation

Measured evidence is archived with manuscript v10. Python 3.12 with Tk is recommended for fresh CI; the local review ran Python 3.13.5. This directory adds verification, not an integrated energy engine.

1. Install `requirements-validation.txt` in the intended source environment. `python run_validation.py` requires ASE, spglib and Gemmi and rejects skipped tests. Use `python validation/literature_reference.py --out <fresh_dir>` to reproduce published-site/group comparison independently of ASE/spglib.
2. Install ICET in that environment (`python -m pip install icet`); execute `python validation/external_comparison.py --out <fresh_dir>`. The script records all 48 spglib and 40 ICET conditions, including disagreements/errors; fixed-cell ICET tests use `sizes=[1]` on the given parent. Tolerance conventions differ. Do not treat a mismatch as a failed material or silently discard it. This script was syntax checked but could not be fully executed in the review environment.
3. On Windows/macOS run `python validation/native_smoke.py --out <fresh_dir>` from the native Python environment with a display; on Linux use a real display or xvfb. This is an automated smoke, not a human user study. The cross-platform CI workflow is prepared, not executed remotely.
4. `python validation/finite_uff_smoke.py --out <fresh_dir>` reproduces the finite C32H16 external RDKit/UFF demonstration. This is not periodic DFT.
5. If Quantum ESPRESSO and a verified carbon PBE UPF are available: `python validation/qe_smoke.py --out <fresh_dir> --pseudo-dir <folder> --ecutwfc <Ry> --ecutrho <Ry> --kmesh 6 6 --threads 4`. Supply pseudopotential-recommended cutoffs and ensure only one matching C PBE UPF in the folder. This calls the real pw.x, archives input/pseudopotential hashes and output, and checks the reported convergence. No QE result is included until actual execution. The UFF result cannot replace this check.
6. For independent human testing use the package's pilot protocol, obtain consent as appropriate, and record unsuccessful tasks as well. No results have been fabricated.

`requirements-tested-linux.txt` records direct packages observed during local rc6 review, not a complete cross-platform lock. Use versioned environment records from each actual platform; dependencies that could not be installed are not assigned guessed versions.

## v14 status update
The earlier missing-dependency statements above describe the original rc6 review only. Separate WSL2 evidence has since completed 68 tests and the spglib/ICET cases. Five QE SCF jobs and three deposited CIF comparisons also completed. No native Windows/macOS results have been obtained in this update. The staged Windows PowerShell runner and CI changes remain to be tested on their target platforms.

## v16 evidence update (rc7 scientific source unchanged)
Run `python validation/graphsene_independent.py --out grs_independent --require-spglib` in the existing WSL environment with Gemmi and spglib. Without the flag, missing spglib is explicitly recorded as not run; the Gemmi/union-find reference still runs. The Cmmm operators are a tested approximate hypothesis on the reconstructed parent, not a space group reported by the original authors. Run `python validation/graphsene_export_audit.py --out grs_export` to regenerate and independently read all 872 N4 representatives and 17 examples. The optional `--archived-models` argument audits the archived examples instead. Neither script performs DFT or assumes physical stability. Use fresh output directories.

## v18 native staging update
Use run_validation_native.py for native validation. Only Windows may skip the documented POSIX mock test. WSL2 rc7 verification completed 75/75 tests and automated graphical smoke, but neither native Windows nor macOS has been verified. The recorded rc7 WSL environment is in requirements-tested-rc7-wsl.txt (not a cross-platform lock).
