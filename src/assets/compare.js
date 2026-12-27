const REVEAL_MS = 1100;

function setPosition(stage, percent) {
  const position = Math.min(100, Math.max(0, percent));
  const handle = stage.querySelector(".handle");

  stage.position = position;
  stage.style.setProperty("--pos", `${position}%`);
  stage.querySelector(".tag-before").classList.toggle("covered", position < 18);
  stage.querySelector(".tag-after").classList.toggle("covered", position > 82);
  handle.setAttribute("aria-valuenow", Math.round(position));
  handle.setAttribute("aria-valuetext", stage.labels.compare_value.replace("{percent}", Math.round(position)));
}

function setLabels(stage, labels) {
  stage.labels = labels;
  stage.querySelector(".before").alt = labels.before_alt;
  stage.querySelector(".after").alt = labels.after_alt;
  stage.querySelector(".tag-before").textContent = labels.before;
  stage.querySelector(".tag-after").textContent = labels.after;
  stage.querySelector(".handle").setAttribute("aria-label", labels.compare);
}

function stopReveal(stage) {
  cancelAnimationFrame(stage.revealFrame);
}

// Desliza la barra desde la foto original hasta el centro para mostrar el cambio
function reveal(stage) {
  stopReveal(stage);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    setPosition(stage, 50);
    return;
  }

  const start = performance.now();
  const step = (now) => {
    const progress = Math.min(1, Math.max(0, (now - start) / REVEAL_MS));
    setPosition(stage, 100 - 50 * (1 - (1 - progress) ** 3));
    if (progress < 1) stage.revealFrame = requestAnimationFrame(step);
  };
  setPosition(stage, 100);
  stage.revealFrame = requestAnimationFrame(step);
}

function enableDragging(stage) {
  const handle = stage.querySelector(".handle");
  const isComparing = () => stage.classList.contains("comparing");

  const follow = (event) => {
    const box = stage.getBoundingClientRect();
    setPosition(stage, ((event.clientX - box.left) / box.width) * 100);
  };
  const release = () => stage.classList.remove("dragging");

  stage.onpointerdown = (event) => {
    if (!isComparing() || event.button !== 0) return;
    event.preventDefault();
    stopReveal(stage);
    stage.setPointerCapture(event.pointerId);
    stage.classList.add("dragging");
    handle.focus({ preventScroll: true });
    follow(event);
  };
  stage.onpointermove = (event) => {
    if (stage.classList.contains("dragging")) follow(event);
  };
  stage.onpointerup = release;
  stage.onpointercancel = release;

  handle.onkeydown = (event) => {
    const step = event.shiftKey ? 10 : 2;
    const targets = {
      ArrowLeft: stage.position - step,
      ArrowDown: stage.position - step,
      ArrowRight: stage.position + step,
      ArrowUp: stage.position + step,
      Home: 0,
      End: 100,
    };
    if (!(event.key in targets)) return;
    event.preventDefault();
    stopReveal(stage);
    setPosition(stage, targets[event.key]);
  };
}

// Streamlit llama a esta función al montar el componente y cada vez que cambian los datos
export default function ({ parentElement, data }) {
  const stage = parentElement.querySelector(".stage");
  const before = stage.querySelector(".before");
  const after = stage.querySelector(".after");

  setLabels(stage, data.labels);
  if (stage.position === undefined) enableDragging(stage);
  setPosition(stage, stage.position ?? 50);

  stage.style.setProperty("--ratio", data.ratio);
  if (before.src !== data.before) before.src = data.before;
  stage.classList.toggle("busy", Boolean(data.status));
  stage.querySelector(".status").textContent = data.status ?? "";
  stage.hidden = false;

  if (!data.after) {
    stopReveal(stage);
    stage.classList.remove("comparing", "dragging");
    after.removeAttribute("src");
  } else if (after.src !== data.after) {
    after.src = data.after;
    after.decode().catch(() => {}).then(() => {
      if (after.src !== data.after) return;
      stage.classList.add("comparing");
      reveal(stage);
    });
  }

  return () => stopReveal(stage);
}
