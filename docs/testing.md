# Testing

## Setup

With the virtual environment active:

```powershell
pip install -r requirements-dev.txt
playwright install chromium
```

## Commands

| Command | What it runs |
|---|---|
| `pytest` | Unit, integration and browser tests, with fake AI models |
| `pytest tests/unit` | Unit tests only |
| `pytest -m integration` | Integration tests only |
| `pytest -m e2e` | Browser tests only. Add `--headed` to watch the browser |
| `pytest -m models` | Restoration with the real models. May download about 1 GB |
| `python scripts/verify.py` | Everything except the real models, plus the minimums below |
| `python scripts/verify.py --skip-mutation` | The same, without mutation testing |

## Levels

| Level | Folder | What it checks |
|---|---|---|
| Unit | `tests/unit/` | Each function separately |
| Integration | `tests/integration/` | The whole app without a browser, using Streamlit's `AppTest`, and the restoration process |
| Browser | `tests/e2e/` | Slider, themes, styles, language and download in Chromium, using Playwright |
| Real models | `tests/integration/test_real_models.py` | That the real models load and return the expected size, also with tiny and elongated photos |

The tests with real models use plain images without faces: they do not check the visual quality of the result, which must be reviewed by eye.

## Minimums

`verify.py` fails if any test fails or any minimum is not reached:

| Measure | Minimum | Last result |
|---|---|---|
| Python coverage, lines and branches, per file and class | 90% | 100% |
| JavaScript coverage, lines, per file | 90% | `compare.js` 98%, `theme.js` 91% |
| Detected mutants | 85% | 96.3% (206 of 214) |

- **Coverage** is measured with `coverage.py` in Python. In JavaScript, Chromium reports what the browser tests have run and `scripts/js_coverage.py` turns it into lines.
- **Mutation** introduces small errors in the Python code with `cosmic-ray` and checks that some test detects them. It works on temporary copies, never on `src/`, and does not run the browser tests.

There is no CI: run `verify.py` before opening a pull request.

## Writing tests

- **Do not import `src.models` at the top of a test.** Use the `ml` fixture, from `tests/conftest.py`: it imports the module with fake `gfpgan` and `zeroscratches`, so torch is not loaded and nothing is downloaded.
- `make_photo` creates plain images and `to_bytes` encodes them as uploaded files.
- The browser tests start `tests/e2e/fake_app.py`, the real app with `FakeRestorer` instead of the AI. Its `upload` and `compare` fixtures return the page with a photo uploaded or already restored.
- Browser tests run without animations and in Spanish. To change it in one test, use `@pytest.mark.browser_context_args(...)`.
- Any uncaught JavaScript error makes a browser test fail.
- If a mutant is equivalent to the original code and cannot be detected, exclude it with `# pragma: no mutate` and explain why.
