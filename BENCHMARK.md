# Synthetic shock batch

Run .venv/Scripts/python.exe scripts/measure.py on Windows with OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. Raw timings, CPU metadata, software versions and errors are in docs/raw.json. Seed 2021. Across 1,000 trades, ten maturities and independent randomized shifts and twists, each calculation includes both bootstraps, key-rate and parallel shocks, scenario and linear comparison. The median was 1.810 ms, p95 2.553 ms and p99 2.976 ms using NumPy linear percentiles. Excludes HTTP and UI.

Maximum absolute factor difference over 20 additional perturbed quote sets was 2.508e-13 against QuantLib. The historical Treasury par fit RMSE was 3.6894 basis points. These errors measure different quantities.

The measurement script overwrites the [committed sample](docs/raw.json). Run it in a separate working copy to preserve the original measurements for comparison.
