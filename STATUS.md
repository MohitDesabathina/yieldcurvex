> **Historical development log.** Checkpoints, pending tasks and artifact paths refer to the local builds described below. Files mentioned here may be absent from this checkout. See the [README](README.md) for usage instructions and notes on reconstructed dates.

# 11 · Building

Read approval row, checked project absence, verified the 13 historical par yields against the US Treasury and reviewed the interpolation formulas. Completed design self-review. No executed checks yet.

## Curve engine

Installed CPython with uv-generated hashes for QuantLib 1.44.1, NumPy 2.6.0, SciPy, FastAPI and tests. setup.bat online exited 0 using a cached verified runtime archive. .venv/Scripts/python.exe -m pytest -q exited 0 with 15 tests in 12.69 s. Repriced each annual swap and independently compared two sets of ten knots against QuantLib across three quote scenarios. Verified analytical forward integrals against numerical quadrature in all four regions, continuity, positive discount shape, sign symmetry, key-rate sum, no shocks, projection-only shock, NSS fit and SQLite crash and lock checks.

## Verification checkpoint

Added FastAPI, React, historical fit and diagram views, Windows and macOS launchers. npm ci --offline with ignored lifecycle scripts passed. npm audit JSON returned zero findings. scripts/audit.py exited 0 for 27 packages. pytest -q exited 0 with 16 tests and a Starlette deprecation warning for the test-only httpx client. scripts/measure.py exited 0 with 1,000 scenarios and 20 perturbed QuantLib comparisons. setup.bat offline and verify.bat full exited 0 including a keyboard tenor change and a restart restoring six years. Inspected light, dark and mobile screens. Enlarged chart axes on narrow screens and removed signed zero. scripts/browser.py passed again, including mobile screenshot review.

## Next action

Run scripts/release.ps1 -Online -StageBase ../../.. and check manifests. Hold for independent review.
