// Theme picker. Streamlit has no API to change the theme, so this operates the selector in its
// menu, which app.css keeps hidden. The change is instant and remembered, without reloading.
// Python side: theme_picker, in src/components.py

const byTestId = (id) => document.querySelector(`[data-testid="${id}"]`);

// Streamlit remembers the chosen theme in localStorage; anything but light or dark is the system one
function currentTheme() {
  const [, saved] =
    Object.entries(localStorage).find(([key]) => key.startsWith(`stActiveTheme-${location.pathname}-v`)) ?? [];
  const name = saved?.replaceAll('"', "");
  return ["Light", "Dark"].includes(name) ? name : "System";
}

function showSelected(root) {
  const selected = currentTheme();
  for (const button of root.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", button.dataset.theme === selected);
  }
}

// Waits for an element for up to 60 frames, about one second
async function waitFor(find) {
  for (let frame = 0; frame < 60; frame++) {
    const element = find();
    if (element) return element;
    await new Promise(requestAnimationFrame);
  }
  return null;
}

async function selectTheme(root, button) {
  const menuButton = byTestId("stMainMenuButton");
  if (!menuButton) return;

  if (!byTestId("stMainMenuList")) menuButton.click();
  const option = await waitFor(() => byTestId(`stMainMenuItem-theme-${button.dataset.theme}`));
  option?.click();
  if (byTestId("stMainMenuList")) menuButton.click();

  requestAnimationFrame(() => {
    showSelected(root);
    button.focus({ preventScroll: true });
  });
}

export default function ({ parentElement, data }) {
  document.documentElement.lang = data.language;
  parentElement.querySelector(".themes").setAttribute("aria-label", data.label);

  for (const button of parentElement.querySelectorAll("button")) {
    const label = data.options[button.dataset.theme];
    button.title = label;
    button.setAttribute("aria-label", label);
    button.onclick = () => selectTheme(parentElement, button);
  }
  showSelected(parentElement);
}
