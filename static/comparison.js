"use strict";
const $ = (s) => document.querySelector(s);
const labels = { reactive: "Reativo", logic: "Lógico", rag: "RAG" };
const outcomes = {
  success: "Ouro encontrado",
  exit: "Saída sem ouro",
  timeout: "Limite de passos",
  death: "Morte",
  error: "Erro",
};
const categories = {
  candidate_only: "Só o comparado",
  baseline_only: "Só a referência",
  both_success: "Ambos com ouro",
  neither_success: "Ambos sem ouro",
};
const fmt = (n, d = 1) =>
  n === null ? "—" : n.toLocaleString("pt-BR", { maximumFractionDigits: d });
const signed = (n) => `${n > 0 ? "+" : ""}${fmt(n)}`;
const staticMode = document.body.dataset.static === "true";
let report,
  pair,
  page = 0,
  lastDataset = "4x4";
function el(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
function busy(on) {
  $("#dataset").disabled = on;
  if ($("#import-file")) $("#import-file").disabled = on;
}
function message(text, error = false) {
  $("#comparison-status").textContent = text;
  $("#comparison-status").classList.toggle("error", error);
}
function mount(data) {
  report = data;
  page = 0;
  for (const id of ["baseline", "candidate"]) {
    $(`#${id}`).replaceChildren();
    for (const a of data.config.agents) {
      const opt = el("option", labels[a]);
      opt.value = a;
      $(`#${id}`).append(opt);
    }
  }
  $("#baseline").value = data.config.agents.includes("reactive")
    ? "reactive"
    : data.config.agents[0];
  $("#candidate").value = data.config.agents.includes("logic")
    ? "logic"
    : data.config.agents.find((a) => a !== $("#baseline").value);
  $("#case-filter").value = "all";
  $("#source-label").textContent = data.source.label;
  $("#report-title").textContent =
    `${data.config.grid_size} × ${data.config.grid_size} · ${data.config.episodes} mapas pareados`;
  $("#config-label").textContent =
    `Sementes ${data.config.seed}–${data.config.seed + data.config.episodes - 1} · poços ${fmt(data.config.pit_density * 100)}% · limite ${data.config.max_steps} passos · ${data.config.episodes * data.config.agents.length} episódios`;
  $("#raw-source").removeAttribute("href");
  if (data.source.kind === "published") $("#raw-source").href = data.source.url;
  $("#rag-note").textContent = data.config.agents.includes("rag")
    ? `Este arquivo inclui RAG. Modelo declarado: ${data.provenance.model || "não informado"}. A página não verifica a execução do modelo nem considera a importação uma nova medição.`
    : "Estes experimentos comparam agentes locais. O desempenho de RAG com um LLM real ainda não foi medido nesta publicação.";
  $("#provenance").textContent =
    `Revisão declarada: ${data.provenance.revision || "não informada"}. Código: ${data.provenance.source_sha256?.slice(0, 16) || "hash não informado"}. Resumos recalculados a partir dos episódios.`;
  $("#comparison-results").hidden = false;
  render();
}
function render() {
  pair = report.comparisons.find(
    (p) =>
      p.baseline === $("#baseline").value &&
      p.candidate === $("#candidate").value,
  );
  const a = report.summary[pair.baseline],
    b = report.summary[pair.candidate];
  $("#insights").replaceChildren();
  for (const [value, text] of [
    [`${signed(pair.success_delta_pp)} pp`, "diferença na taxa de sucesso"],
    [signed(b.success - a.success), "mapas a mais com ouro"],
    [fmt(pair.worlds, 0), "mapas idênticos comparados"],
  ]) {
    const box = el("article", undefined, "insight");
    box.append(el("strong", value), el("span", text));
    $("#insights").append(box);
  }
  $("#interpretation").textContent =
    `${labels[pair.candidate]} encontrou ouro em ${b.success} mapas; ${labels[pair.baseline]}, em ${a.success}. ${pair.candidate_only} vitórias ocorreram só no comparado, e ${pair.baseline_only} só na referência. A diferença descreve esta amostra.`;
  $("#success-chart").replaceChildren();
  $("#outcome-chart").replaceChildren();
  for (const [agent, stats] of [
    [pair.baseline, a],
    [pair.candidate, b],
  ]) {
    const row = el(
        "div",
        undefined,
        `chart-row ${agent === pair.candidate ? "candidate" : ""}`,
      ),
      label = el("div", undefined, "chart-label");
    label.append(
      el("span", labels[agent]),
      el(
        "strong",
        `${fmt(stats.success_rate * 100)}% · ${stats.success}/${stats.episodes}`,
      ),
    );
    const track = el("div", undefined, "bar-track"),
      bar = el("span", undefined, "rate-bar"),
      ci = el("span", undefined, "ci-line");
    bar.style.width = `${stats.success_rate * 100}%`;
    ci.style.left = `${stats.success_ci95[0] * 100}%`;
    ci.style.width = `${(stats.success_ci95[1] - stats.success_ci95[0]) * 100}%`;
    track.setAttribute("aria-hidden", "true");
    track.append(bar, ci);
    row.append(
      label,
      track,
      el(
        "small",
        `IC 95%: ${fmt(stats.success_ci95[0] * 100)}–${fmt(stats.success_ci95[1] * 100)}%`,
      ),
    );
    $("#success-chart").append(row);
    const outcome = el("div", undefined, "chart-row"),
      stack = el("div", undefined, "stack");
    outcome.append(el("div", labels[agent], "chart-label"));
    const text = [];
    for (const key of ["success", "exit", "timeout", "death", "error"]) {
      const segment = el("span", undefined, key);
      segment.style.width = `${(stats[key] / stats.episodes) * 100}%`;
      segment.title = `${outcomes[key]}: ${stats[key]}`;
      stack.append(segment);
      text.push(`${outcomes[key]}: ${stats[key]}`);
    }
    stack.setAttribute("aria-hidden", "true");
    outcome.append(stack, el("small", text.join(" · ")));
    $("#outcome-chart").append(outcome);
  }
  $("#baseline-name").textContent = $("#case-base-name").textContent =
    labels[pair.baseline];
  $("#candidate-name").textContent = $("#case-candidate-name").textContent =
    labels[pair.candidate];
  $("#efficiency tbody").replaceChildren();
  for (const [label, key, unit] of [
    ["Passos / episódio", "average_steps", ""],
    ["Passos / vitória", "average_steps_on_success", ""],
    ["Recompensa média", "average_reward", ""],
    ["Tempo mediano / episódio", "median_latency_ms", " ms"],
    ["Tempo p95 / episódio", "p95_latency_ms", " ms"],
    ["Tokens reportados", "total_tokens", ""],
  ]) {
    const row = el("tr");
    row.append(el("th", label));
    row.firstChild.scope = "row";
    for (const s of [a, b])
      row.append(
        el("td", s[key] === null ? "Sem vitórias" : `${fmt(s[key], 2)}${unit}`),
      );
    $("#efficiency tbody").append(row);
  }
  $("#paired-counts").replaceChildren();
  for (const [key, label] of Object.entries(categories)) {
    const n = el("span");
    n.append(
      el("b", pair[key]),
      document.createTextNode(` ${label.toLowerCase()}`),
    );
    $("#paired-counts").append(n);
  }
  renderCases();
}
function filtered() {
  const filter = $("#case-filter").value;
  return pair.rows.filter(
    (r) =>
      filter === "all" ||
      (filter === "different"
        ? ["candidate_only", "baseline_only"].includes(r.category)
        : r.category === filter),
  );
}
function renderCases() {
  const rows = filtered(),
    pages = Math.max(1, Math.ceil(rows.length / 20));
  page = Math.min(page, pages - 1);
  $("#case-table tbody").replaceChildren();
  for (const row of rows.slice(page * 20, page * 20 + 20)) {
    const tr = el("tr");
    tr.append(
      el("td", row.seed),
      el("td", outcomes[row.baseline.outcome], row.baseline.outcome),
      el("td", outcomes[row.candidate.outcome], row.candidate.outcome),
      el("td", signed(row.reward_delta)),
      el("td", signed(row.steps_delta)),
    );
    if (!staticMode) {
      const cell = el("td"),
        link = el("a", "Simular mapa ↗", "case-link");
      link.href = `/?${new URLSearchParams({ seed: row.seed, grid_size: report.config.grid_size, pit_density: report.config.pit_density, episodes: 1 })}`;
      cell.append(link);
      tr.append(cell);
    }
    $("#case-table tbody").append(tr);
  }
  $("#empty-cases").hidden = rows.length !== 0;
  $("#previous-page").disabled = page === 0;
  $("#next-page").disabled = page >= pages - 1;
  $("#page-label").textContent =
    `Página ${page + 1}/${pages} · ${rows.length} mapas`;
}
async function loadDataset() {
  busy(true);
  message("Carregando resultados medidos…");
  try {
    const key = $("#dataset").value;
    const response = await fetch(
      `${document.body.dataset.sourceBase}${key}${staticMode ? ".json" : ""}`,
    );
    if (!response.ok)
      throw new Error(
        "Não foi possível carregar o experimento. Tente selecionar novamente.",
      );
    mount(await response.json());
    lastDataset = key;
    message(
      "Resultados publicados carregados. Nenhum agente foi executado agora.",
    );
  } catch (error) {
    $("#dataset").value = lastDataset;
    message(error.message, true);
  } finally {
    busy(false);
  }
}
$("#dataset").addEventListener("change", loadDataset);
for (const id of ["baseline", "candidate"])
  $(`#${id}`).addEventListener("change", () => {
    const other = id === "baseline" ? "candidate" : "baseline";
    if ($("#baseline").value === $("#candidate").value)
      $(`#${other}`).value = report.config.agents.find(
        (a) => a !== $(`#${id}`).value,
      );
    page = 0;
    render();
  });
$("#case-filter").addEventListener("change", () => {
  page = 0;
  renderCases();
});
$("#previous-page").addEventListener("click", () => {
  page--;
  renderCases();
});
$("#next-page").addEventListener("click", () => {
  page++;
  renderCases();
});
$("#export-comparison").addEventListener("click", () => {
  const fields = [
    "seed",
    "reference",
    "candidate",
    "reference_outcome",
    "candidate_outcome",
    "reward_delta",
    "steps_delta",
    "world_sha",
  ];
  const rows = filtered().map((r) => [
    r.seed,
    pair.baseline,
    pair.candidate,
    r.baseline.outcome,
    r.candidate.outcome,
    r.reward_delta,
    r.steps_delta,
    r.baseline.world_sha,
  ]);
  const blob = new Blob(
      [[fields, ...rows].map((r) => r.join(",")).join("\n")],
      { type: "text/csv;charset=utf-8" },
    ),
    url = URL.createObjectURL(blob),
    a = el("a");
  a.href = url;
  a.download = `pares-${pair.baseline}-${pair.candidate}-${report.config.grid_size}x${report.config.grid_size}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$("#import-file")?.addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  busy(true);
  message("Validando o pareamento e recalculando as métricas…");
  try {
    if (file.size > 20 * 1024 * 1024)
      throw new Error(
        "O limite é 20 MB. Exporte sem --trace para reduzir o arquivo.",
      );
    const response = await fetch("/api/reports/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: await file.text(),
    });
    const data = await response
      .json()
      .catch(() => ({ error: "Não foi possível analisar este arquivo." }));
    if (!response.ok) throw new Error(data.error);
    mount(data);
    message(
      "Arquivo importado. Origem declarada, não verificada. Nenhuma chamada a LLM foi feita.",
    );
  } catch (error) {
    message(error.message, true);
  } finally {
    event.target.value = "";
    busy(false);
  }
});
loadDataset();
