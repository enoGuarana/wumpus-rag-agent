"use strict";
// Comparison links fill a fresh simulation; never silently substitute stored runs.
const preset = new URLSearchParams(location.search);
for (const [name, min, max] of [
  ["seed", 0, 2147483647],
  ["episodes", 1, 30],
  ["grid_size", 2, 8],
  ["pit_density", 0, 0.4],
]) {
  if (!preset.has(name)) continue;
  const value = Number(preset.get(name));
  if (
    !Number.isFinite(value) ||
    value < min ||
    value > max ||
    (name !== "pit_density" && !Number.isInteger(value))
  )
    continue;
  const input = document.querySelector(`[name="${name}"]`);
  if (
    input.tagName === "SELECT" &&
    ![...input.options].some((o) => Number(o.value) === value)
  ) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = String(value);
    input.append(option);
  }
  input.value = String(value);
}
const $ = (selector) => document.querySelector(selector);
const names = { logic: "Lógico", reactive: "Reativo", rag: "RAG" };
const outcomes = {
  success: "Ouro encontrado",
  death: "Morte",
  exit: "Saída sem ouro",
  timeout: "Limite de passos",
  error: "Erro de execução",
};
const actions = {
  FORWARD: "Avançar",
  TURN_LEFT: "Virar à esquerda",
  TURN_RIGHT: "Virar à direita",
  GRAB: "Recolher ouro",
  SHOOT: "Atirar",
  CLIMB: "Sair da caverna",
};
let report,
  selectedAgent = "logic",
  selectedEpisode = 1,
  step = 0,
  timer;
const format = (n, digits = 1) =>
  n.toLocaleString("pt-BR", { maximumFractionDigits: digits });
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function stop() {
  clearInterval(timer);
  timer = undefined;
  $("#play").textContent = "Reproduzir";
}
function current() {
  return report.episodes.find(
    (r) => r.agent === selectedAgent && r.episode === selectedEpisode,
  );
}
function renderMetrics() {
  const root = $("#metrics");
  root.replaceChildren();
  for (const [agent, s] of Object.entries(report.summary)) {
    const card = node("article", undefined, "metric-card"),
      top = node("div", undefined, "metric-top");
    top.append(
      node("h3", names[agent]),
      node("span", `${s.episodes} episódios`),
    );
    card.append(top);
    card.append(
      node("div", `${format(s.success_rate * 100)}%`, "success-value"),
      node(
        "div",
        `sucesso · IC 95%: ${format(s.success_ci95[0] * 100)}–${format(s.success_ci95[1] * 100)}%`,
        "metric-sub",
      ),
    );
    const counts = node("div", undefined, "outcomes");
    for (const key of ["success", "death", "exit", "timeout", "error"]) {
      const item = node("span");
      item.append(
        node("b", s[key]),
        document.createTextNode(` ${outcomes[key].toLowerCase()}`),
      );
      counts.append(item);
    }
    const values = node("div", undefined, "metric-numbers");
    for (const [label, value] of [
      ["Passos / episódio", format(s.average_steps)],
      ["Recompensa média", format(s.average_reward)],
      ["Tempo / episódio", `${format(s.average_latency_ms, 2)} ms`],
    ]) {
      const box = node("div", label);
      box.append(node("strong", value));
      values.append(box);
    }
    card.append(counts, values);
    root.append(card);
  }
}
function renderReplay() {
  const row = current(),
    history = row.trace;
  step = Math.min(step, history.length);
  const frame = history[step - 1],
    pos = frame?.position || [0, 0],
    direction = frame?.direction || "NORTH",
    size = row.layout.size;
  const visited = new Set([
    "0,0",
    ...history.slice(0, step).map((f) => f.position.join(",")),
  ]);
  $("#grid").style.gridTemplateColumns = `repeat(${size}, 1fr)`;
  $("#grid").style.gridTemplateRows = `repeat(${size}, 1fr)`;
  $("#grid").replaceChildren();
  const revealed = $("#reveal").checked;
  for (let y = size - 1; y >= 0; y--)
    for (let x = 0; x < size; x++) {
      const key = `${x},${y}`,
        seen = visited.has(key),
        cell = node("div", undefined, `cell${seen ? " visited" : ""}`);
      const same = (p) => p[0] === x && p[1] === y;
      let symbol = "",
        label = seen ? "visitada" : "desconhecida",
        kind = "";
      if (seen || revealed) {
        if (row.layout.pits.some(same)) {
          symbol = "○";
          label = "poço";
          kind = "pit";
          cell.classList.add("danger");
        } else if (same(row.layout.wumpus)) {
          symbol = frame?.wumpus_alive === false ? "×" : "W";
          label = frame?.wumpus_alive === false ? "Wumpus abatido" : "Wumpus";
          kind = "monster";
          cell.classList.add("danger");
        } else if (
          same(row.layout.gold) &&
          !(frame?.done && row.outcome === "success")
        ) {
          symbol = "◆";
          label = "ouro";
          kind = "gold";
          cell.classList.add("treasure");
        } else if (x === 0 && y === 0) {
          symbol = "⌂";
          label = "entrada";
        }
      } else symbol = "·";
      cell.append(
        node("span", symbol, `tile-content ${kind}`),
        node("span", key, "coordinate"),
      );
      if (same(pos)) {
        cell.append(
          node(
            "span",
            { NORTH: "↑", EAST: "→", SOUTH: "↓", WEST: "←" }[direction],
            "explorer",
          ),
        );
        label += `, agente ${direction}`;
      }
      cell.setAttribute("aria-label", `${key}: ${label}`);
      cell.title = cell.getAttribute("aria-label");
      $("#grid").append(cell);
    }
  $("#world-label").textContent = `SEMENTE ${row.seed} · ${size} × ${size}`;
  $("#outcome").textContent =
    step === history.length
      ? `Final: ${outcomes[row.outcome]}`
      : "Replay do episódio";
  $("#action").textContent = frame ? actions[frame.action] : "Posição inicial";
  $("#reason").textContent =
    frame?.reason ||
    "O agente inicia na entrada, olhando para o norte. Avance para observar a primeira decisão.";
  $("#percepts").replaceChildren();
  if (frame)
    for (const [key, label] of Object.entries({
      stench: "Fedor",
      breeze: "Brisa",
      glitter: "Brilho",
      bump: "Colisão",
      scream: "Grito",
    }))
      $("#percepts").append(
        node(
          "span",
          `${frame.percept[key] ? "✓" : "−"} ${label}`,
          frame.percept[key] ? "on" : "",
        ),
      );
  else $("#percepts").append(node("span", "Nenhuma ação executada"));
  $("#step-count").textContent = `${step} / ${history.length}`;
  $("#reward").textContent = format(
    history.slice(0, step).reduce((sum, f) => sum + f.reward, 0),
  );
  $("#position").textContent = `(${pos.join(", ")})`;
  $("#timeline").max = history.length;
  $("#timeline").value = step;
  $("#back").disabled = step === 0;
  $("#next").disabled = step === history.length;
}
$("#experiment").addEventListener("submit", async (e) => {
  e.preventDefault();
  stop();
  $("#run").disabled = true;
  $("#results").hidden = true;
  $("#status").classList.remove("error");
  $("#status").textContent = "Executando os agentes nos mesmos mapas…";
  const config = Object.fromEntries(
    [...new FormData(e.target)].map(([k, v]) => [k, Number(v)]),
  );
  try {
    const response = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.error || `Falha na simulação (${response.status}).`);
    }
    report = await response.json();
    selectedEpisode = 1;
    step = 0;
    $("#episode").replaceChildren();
    for (let i = 1; i <= report.config.episodes; i++) {
      const option = node(
        "option",
        `Episódio ${i} · seed ${report.config.seed + i - 1}`,
      );
      option.value = i;
      $("#episode").append(option);
    }
    renderMetrics();
    renderReplay();
    $("#results").hidden = false;
    $("#status").textContent =
      `Concluído: ${report.config.episodes * 2} execuções em ${report.config.episodes} mapas pareados. RAG disponível pela CLI.`;
  } catch (err) {
    $("#status").textContent = err.message;
    $("#status").classList.add("error");
  } finally {
    $("#run").disabled = false;
  }
});
$("#episode").addEventListener("change", (e) => {
  stop();
  selectedEpisode = Number(e.target.value);
  step = 0;
  renderReplay();
});
document.querySelectorAll("[data-agent]").forEach((button) =>
  button.addEventListener("click", () => {
    stop();
    selectedAgent = button.dataset.agent;
    document
      .querySelectorAll("[data-agent]")
      .forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    step = 0;
    renderReplay();
  }),
);
$("#timeline").addEventListener("input", (e) => {
  stop();
  step = Number(e.target.value);
  renderReplay();
});
$("#reveal").addEventListener("change", renderReplay);
$("#back").addEventListener("click", () => {
  stop();
  step = Math.max(0, step - 1);
  renderReplay();
});
$("#next").addEventListener("click", () => {
  stop();
  step = Math.min(current().trace.length, step + 1);
  renderReplay();
});
$("#play").addEventListener("click", () => {
  if (timer) {
    stop();
    return;
  }
  if (step >= current().trace.length) step = 0;
  $("#play").textContent = "Pausar";
  timer = setInterval(() => {
    step++;
    renderReplay();
    if (step >= current().trace.length) stop();
  }, 650);
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
function download(content, type, name) {
  const url = URL.createObjectURL(new Blob([content], { type })),
    a = node("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
$("#json").addEventListener("click", () =>
  download(
    JSON.stringify(report, null, 2),
    "application/json",
    `wumpus-seed-${report.config.seed}.json`,
  ),
);
$("#csv").addEventListener("click", () => {
  const fields = [
    "agent",
    "episode",
    "seed",
    "world_sha",
    "outcome",
    "steps",
    "reward",
    "tokens",
    "latency_ms",
    "error_type",
  ];
  download(
    [
      fields.join(","),
      ...report.episodes.map((row) =>
        fields.map((key) => row[key] ?? "").join(","),
      ),
    ].join("\n"),
    "text/csv",
    `wumpus-seed-${report.config.seed}.csv`,
  );
});
