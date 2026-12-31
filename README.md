# YieldCurveX

Bootstrap interest rate curves and reprice cash flows under changes to market quotes. Split the combined price move between quote families by averaging the two possible orders of recalibration.

[Implementation](curves.py) · [Tests](tests/test_curves.py) · [Specification](SPEC.md) · [Screenshot](docs/light.png) · [CI runs](https://github.com/MohitDesabathina/yieldcurvex/actions/workflows/ci.yml)

[Regression test](https://github.com/MohitDesabathina/yieldcurvex/blob/f681e44a05ddd844c44ccd7a0c9d65b3fc3ae98e/tests/test_curves.py#L9) · Discount and projection effects must sum to the repricing result even when the two curves move in opposite directions.

> **Project history.** A [commit dated March 14, 2021](https://github.com/MohitDesabathina/yieldcurvex/blob/4abc3a2d14686cb476fc30adf761df4f32764e64/data/treasury.csv#L2) contains Treasury observations labeled January 2, 2024. Commit dates include reconstructed milestones. Published on GitHub in December 2026. [Development notes](STATUS.md) explain the dates and the scope of the tests.

Scenario attribution recalibrates the annual curves with each family of shifted quotes alone,
then compares with the simultaneous move. Allocations average both orders of applying
the shifts. Interaction is already allocated. Linear tenor contributions use quote DV01
and are a separate approximation. Isolated invalid calibrations suppress the breakdown.

Synthetic annual swaps and a separate dated Treasury par yield fit. Educational use only. See SPEC.md for sources and conventions.

## Local installation

On Windows x64 run setup.bat online then run.bat. Open http://127.0.0.1:8811/ and stop with Ctrl+C. Run verify.bat fast or verify.bat full. For macOS use sh setup.sh online, sh run.sh and sh verify.sh full. Both macOS targets are unverified and depend on compatible wheels. Full checks require Chrome for the DevTools pipe. Node 24.22.3 and the browser build dependencies are installed locally by setup.

For offline setup copy .tools/cache/runtime and .tools/cache/wheels, the Node distribution archive in .tools and .tools/npm/_cacache from a verified installation on the same platform into matching paths in a fresh extraction and pass offline to setup. Setup verifies the archive before extraction, builds a virtual environment and installs from a hash-locked wheel cache. Run the PowerShell 7 release script from the project directory with -Online -StageBase followed by a short existing staging path for clean source checks. It retains fresh installations, stage logs and hashes under .runtime.

Only save synthetic settings. Settings live in .runtime/scenario.db. Keep the loopback server private. Anyone with local access can modify settings. If a save conflicts, reload before retrying. Preserve a damaged settings file and use a fresh directory for recovery.

## Reading the results

Select the swap side, coupon, years and notional. Change the discount and projection quote shifts independently. Twist subtracts the supplied basis points at one year and adds them at ten years. Calculate reprices, Save also persists. The base curve graph and key-rate table describe unshocked quotes. Scenario P&L is full repricing on the shocked inputs. Two separate expandable tables provide curve factors and historical fit residuals. On a phone scroll charts horizontally.

The dated Treasury fit uses 13 par yields. Positive synthetic discount and projection curves drive the swap. An annual par quote fixes its own floating leg PV by construction. Consequently bumps to earlier projection quotes can have zero net PV sensitivity for this aligned annual swap. See tests/test_curves.py for the independent comparison. QuantLib runs in tests and measurement, outside the concurrent API.
