# AI photo enhancer

Web app that restores old photos: it removes scratches with [zeroscratches](https://pypi.org/project/zeroscratches/) and enhances faces with [GFPGAN](https://github.com/TencentARC/GFPGAN). Photos are processed on the machine that runs the app.

![The slider moves over a scratched 19th-century portrait and shows it restored](docs/images/demo.gif)

**Contents:** [Features](#features) · [How it works](#how-it-works) · [Installation](#installation) · [Usage](#usage) · [Configuration](#configuration) · [Limitations](#limitations) · [Security](#security) · [Tests](#tests) · [Project structure](#project-structure)

## Features

- **Scratch removal**, which can be turned off to keep more detail.
- **Face enhancement** of every face detected in the photo.
- **Before/after comparison** with a slider, by mouse, touch or keyboard.
- **Download in PNG**, at twice the size of the processed photo.
- **Spanish and English**, with system, light and dark themes, on desktop and mobile.

| Start | Dark theme | Mobile |
|:---:|:---:|:---:|
| <img src="docs/images/home.png" width="360" alt="Start page, with the area to drop a photo"> | <img src="docs/images/dark.png" width="300" alt="Before/after comparison in the dark theme"> | <img src="docs/images/mobile.png" width="150" alt="Before/after comparison on a narrow screen"> |

## How it works

```mermaid
flowchart LR
    photo([Old photo]) --> choice{Remove<br/>scratches?}
    choice -->|Yes| small[Reduce to<br/>1024 px]
    small --> scratches[Remove scratches<br/>zeroscratches]
    choice -->|No| large[Reduce to<br/>2048 px]
    scratches --> faces[Enhance faces<br/>and enlarge ×2<br/>GFPGAN]
    large --> faces
    faces --> result([Compare and<br/>download PNG])
```

Only photos larger than those limits are reduced. The code is explained in [docs/architecture.md](docs/architecture.md).

## Installation

Requires Python 3.11. On Windows (PowerShell):

```powershell
git clone https://github.com/JLBuenoR/photo-enhancer.git
cd photo-enhancer
py -3.11 -m venv venv311
venv311\Scripts\Activate.ps1
pip install -r requirements.txt
```

The first restoration downloads the models, about 1 GB, so it needs an internet connection and can take several minutes.

## Usage

Run this from the project folder:

```powershell
streamlit run app.py
```

1. Upload a JPG or PNG photo.
2. Turn off "Remove scratches" if the photo has none: you will keep more detail.
3. Click "Enhance photo".
4. Drag the slider over the photo to compare before and after. The arrow keys also work; hold Shift for bigger steps.
5. Download the result.

The language and theme are chosen at the top. By default, the theme is the system one and the language depends on the browser: Spanish if it is set to Spanish, English otherwise. The language is kept in the URL, for example `?lang=en`.

## Configuration

The settings are in `CONFIG`, in [config.py](config.py):

| Setting | Default | Purpose |
|---|---|---|
| `scratch_max_side` | 1024 | Maximum longest side, in px, before processing when removing scratches |
| `max_side` | 2048 | The same, without scratch removal |
| `upscale` | 2 | How many times the result is enlarged |
| `preview_max_side` | 1600 | Maximum longest side, in px, of the previews. The download is not affected |
| `allowed_formats` | `jpg`, `jpeg`, `png` | Accepted file extensions |
| `model_url`, `arch`, `channel_multiplier` | GFPGAN v1.3 | Face model. They must match each other |
| `enhancement_weight` | 0.5 | No effect with the current model: GFPGAN ignores it when `arch` is `clean` |

Raising the size limits keeps more detail, but needs more memory and time. The theme colors are in [.streamlit/config.toml](.streamlit/config.toml).

## Limitations

- Large photos are reduced to the limits above before being processed, and the result is then enlarged ×2. For example, a 3000×1500 photo gives 2048×1024 when removing scratches and 4096×2048 otherwise.
- If no face is detected, the app says so and only the rest of the process is applied.
- The AI rebuilds the damaged areas and may invent details that were not in the photo.
- Transparent areas of a PNG lose their transparency and usually turn black.
- The result does not keep the color profile (ICC) of the original.

## Security

- **Local only:** the app only accepts connections from the computer that runs it. To open it from other devices on a network you trust, such as a phone, run `streamlit run app.py --server.address 0.0.0.0`. It has no login or usage limits, so do not expose it to the internet as it is.
- **Old PyTorch:** GFPGAN depends on `basicsr`, which does not work with recent versions of `torch` and `torchvision`. The pinned `torch` 2.0.1 has known vulnerabilities; the most serious ones involve loading malicious model files. Do not replace the models with files from sources you do not trust.
- **Model downloads:** the models come from the GitHub releases of their authors and from Hugging Face, and the app does not verify their checksums.

## Tests

```powershell
pip install -r requirements-dev.txt
playwright install chromium
pytest
```

`python scripts/verify.py` also checks the minimum coverage and mutation score. See [docs/testing.md](docs/testing.md).

## Project structure

| Path | Contents |
|---|---|
| `app.py` | Entry point |
| `config.py` | Page and restoration settings |
| `.streamlit/config.toml` | Streamlit settings, network access and theme colors |
| `src/ui.py` | Streamlit interface |
| `src/components.py` | Before/after slider and theme picker |
| `src/i18n.py` | Texts in Spanish and English |
| `src/assets/` | HTML, CSS, JavaScript and flags of the interface |
| `src/models.py` | `PhotoRestorer`, `ScratchRemover` and `ImageEnhancer` |
| `src/utils.py` | Image loading, conversion and resizing |
| `tests/` | Unit, integration and browser tests |
| `scripts/` | Test, coverage and mutation checks |
| `docs/` | [Architecture](docs/architecture.md), [testing](docs/testing.md) and images |

## Credits

- Models: [GFPGAN](https://github.com/TencentARC/GFPGAN) and [zeroscratches](https://pypi.org/project/zeroscratches/), based on [Bringing Old Photos Back to Life](https://github.com/microsoft/Bringing-Old-Photos-Back-to-Life). They are installed separately, under their own licenses: [GFPGAN's](https://github.com/TencentARC/GFPGAN/blob/master/LICENSE) includes components limited to non-commercial use.
- Sample photo: [unidentified man](https://commons.wikimedia.org/wiki/File:Unidentifed_man_(ambrotype)_NLW3363756.jpg), by John Thomas, circa 1875. The National Library of Wales, public domain. Cropped, and restored with this app.
