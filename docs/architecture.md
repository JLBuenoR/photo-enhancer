# Architecture

How the app works inside, for anyone who is going to change it. To install and use it, see the [README](../README.md).

## Overview

```mermaid
flowchart LR
    app[app.py] --> ui[src/ui.py]
    ui --> components[src/components.py]
    ui --> i18n[src/i18n.py]
    ui --> models[src/models.py]
    components --> assets[src/assets/]
    models --> scratches[zeroscratches]
    models --> gfpgan[GFPGAN]
```

The interface only knows one method of the AI side: `PhotoRestorer.restore(image, remove_scratches)`, which returns the restored image and the number of detected faces.

## Restoration

`PhotoRestorer` follows these steps:

1. **Limit the size** to `scratch_max_side` or `max_side`, depending on whether scratches are removed.
2. **Remove the scratches** (optional), with `ScratchRemover`. The model fails with sides under 24 px, so smaller images are extended by repeating their edges and cropped afterwards. It also rounds the dimensions to multiples of 16, so the result is resized back.
3. **Enhance the faces**, with `ImageEnhancer`. GFPGAN also enlarges the image ×2; the background is only resized.

Keep in mind:

- **Colors:** the app works with PIL RGB images, but GFPGAN takes and returns BGR arrays. Convert them with `pil_to_bgr` and `bgr_to_pil`, from `src/utils.py`.
- **No faces:** GFPGAN only resizes the image and gives no warning. That is why the number of faces is returned.
- **Concurrency:** `get_restorer()` shares one `PhotoRestorer` among all sessions, to load the models once. GFPGAN keeps state for each image, so a `Lock` per model prevents simultaneous inferences: other users wait for their turn.
- **Truncated photos:** importing `zeroscratches` makes Pillow accept them in the whole process. `src/models.py` turns that off again, so they are always rejected.
- **Slow import:** `src.models` loads torch. It is imported inside `get_restorer()` so that the page appears without waiting for it.
- **GPU:** both libraries use CUDA if PyTorch detects it, and the CPU otherwise.

The weights are downloaded on first use to three places: `gfpgan/weights/` in the working directory, `gfpgan/weights/` inside the installed `gfpgan` package, and the Hugging Face cache.

## Interface flow

Streamlit runs the whole script again on every interaction. `photo_key`, made of the file's hash and the scratch option, tells which photo and options each piece of state belongs to:

| `st.session_state` | Contents |
|---|---|
| `result` | `(photo_key, data)` of the last restoration. Only shown if the key matches the current photo and options |
| `requested` | `photo_key` of the photo waiting to be restored |
| `restore_failed` | Whether the last restoration failed. Shown once |
| `lang`, `remove_scratches`, `photo` | Values of the widgets |

A restoration takes two runs of the script:

```mermaid
sequenceDiagram
    actor User
    participant UI as src/ui.py
    participant State as session_state
    participant AI as PhotoRestorer
    User->>UI: Click "Enhance photo"
    UI->>State: Save requested
    Note over UI: Run 1
    UI-->>User: Page with the progress and disabled controls
    UI->>AI: restore(image, remove_scratches)
    AI-->>UI: Restored image and number of faces
    UI->>State: Save result, remove requested
    UI->>UI: st.rerun()
    Note over UI: Run 2
    UI-->>User: Comparison and download
```

If the restoration fails, `restore_failed` is saved instead of the result, and the second run shows the error and the button to try again.

`requested` is kept until the restoration ends. If the user changes the language or theme midway, Streamlit interrupts the script and the next run starts the restoration again instead of losing it. Changing the photo does cancel the request.

## Components

The slider (`compare.*`) and the theme picker (`theme.*`) use `st.components.v2`, without external dependencies. Streamlit calls their JavaScript function again every time the data changes, so it must be safe to run repeatedly.

The photos are sent to the browser as reduced JPEG previews. Only the download contains the full-size PNG.

### Dependence on Streamlit's internals

Streamlit has no API for two things the app needs, so it relies on Streamlit's internal page structure. That is why the `streamlit` version is pinned. When upgrading it, check:

- **Theme:** `theme.js` changes it by operating Streamlit's own menu, which `app.css` hides. It requires `toolbarMode = "viewer"` in `.streamlit/config.toml`, and reads the current theme from `localStorage`.
- **File uploader:** its texts cannot be translated. `app.css` hides them and shows those defined by `render_styles` as CSS variables, locating the elements by their `data-testid`.

The browser tests cover both.

## Common changes

**See your changes.** Restart Streamlit after editing `src/components.py`, `compare.*`, `theme.*` or `.streamlit/config.toml`. `app.css` is read on every run.

**Add a text.** Every visible text goes in `TEXTS`, in `src/i18n.py`, with the same key in each language.

**Add a language.**

1. Add it to `LANGUAGES` and `TEXTS`.
2. Create `src/assets/flag-<code>.svg`. Flags are images because Windows does not show flag emojis.
3. To detect it from the browser, update `default_language`.

**Upgrade dependencies.** Do not upgrade `torch`, `torchvision` or `numpy` separately: `basicsr`, used by GFPGAN, imports `torchvision.transforms.functional_tensor`, removed in later versions of `torchvision`, and `numpy` must stay below 2.
