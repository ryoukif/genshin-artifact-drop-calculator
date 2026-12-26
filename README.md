# Genshin Artifact Drop Calculator

Plan a 5★ artifact farm in a max-level Domain of Blessing. The calculator uses weighted stat draws and shows both the chance per artifact and the chance per 20-Resin run.

**[Download the Windows app](https://github.com/ryoukif/genshin-artifact-drop-calculator/releases/latest/download/ArtifactDropCalculator.exe)** · [Release notes](https://github.com/ryoukif/genshin-artifact-drop-calculator/releases/latest) · [Model and sources](docs/TECHNICAL_REFERENCE.md)

## Use the calculator

On Windows, run the downloaded **`ArtifactDropCalculator.exe`**. The standalone app includes Python and the technical reference. You can also [run from source](#run-from-source).

1. Choose one set or either of the two, the piece and its main stat.
2. Select the starting count. **Any** accepts both three and four active substats at +0. Click any substats you require. All selected stats must be present. Click again to deselect.
3. Set **Planned runs** and **Resin per day**. The results update immediately.

**Average until the first match** estimates the long-run mean cost of farming until you succeed. **Your farming plan** estimates the cost of completing the chosen number of runs and the probability of at least one match. Days are fractional days of the allocated Resin budget.

For an Elemental Mastery goblet of one specific set, 100 runs cost 2,000 Resin and give about a 23.4% chance of at least one match. The average wait is about 376 runs. Neither number guarantees a drop.

![Elemental Mastery goblet, 100-run plan](screenshots/app_light_mode.png)

![Four starting substats including both CRIT stats on a Pyro goblet](screenshots/app_dark_mode.png)

## Model and sources

Open **Model & sources** in the application or read the [technical reference](docs/TECHNICAL_REFERENCE.md) for rate tables, assumptions, derivations, worked examples and external references. The bundled reference is available offline. Following source links requires a connection.

- [Probability model and farming calculations](drop_model.py) — standard library only.
- [PyQt5 interface](artifact_drop_calculator.py) — selection constraints, live results and reference viewer.
- [Model tests](tests/test_drop_model.py) and [Qt tests](tests/test_ui.py) — exact ordered-draw comparisons, boundary conditions and interaction checks.

## Run from source

Use Python 3.8+ with PyQt5 5.15. Run these commands in the repository directory.

```powershell
python -m pip install -r requirements.txt
python artifact_drop_calculator.py
```

## Verification

```powershell
python -m unittest discover -s tests -v
python artifact_drop_calculator.py --self-test
```

The self-test loads the UI offscreen, checks the Elemental Mastery example and verifies access to the bundled reference. Exit code 0 indicates success.

## Build a standalone Windows executable

The Windows build uses Python 3.14 and PyInstaller 6.18. Run the following in PowerShell.

```powershell
python -m pip install "pyinstaller==6.18.0"
python -m PyInstaller --onefile --windowed --name GenshinArtifactCalculator --icon icon.ico --add-data "docs/TECHNICAL_REFERENCE.md:docs" --add-data "icon.ico:." --add-data "LICENSE:." --log-level WARN artifact_drop_calculator.py
Copy-Item -LiteralPath .\dist\GenshinArtifactCalculator.exe -Destination .\dist\ArtifactDropCalculator.exe
$check = Start-Process -FilePath .\dist\ArtifactDropCalculator.exe -ArgumentList '--self-test' -WindowStyle Hidden -Wait -PassThru
if ($check.ExitCode -ne 0) { throw "Calculator self-test failed" }
```

The build includes the icon, technical reference and [MIT project license](LICENSE).
