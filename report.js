"use strict";

const data = window.REPORT_DATA;
const $ = id => document.getElementById(id);
const money = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP", maximumFractionDigits: 0 });
const cash = cents => money.format(cents / 100);
const pct = (value, base) => base ? (value / base * 100).toFixed(1) + "%" : "—";
const style = value => value > 0 ? "over" : value < 0 ? "under" : "";
const signed = value => (value > 0 ? "+" : "") + cash(value);
const total = rows => rows.reduce((sum, row) => [sum[0] + row.budget_cents, sum[1] + row.actual_cents], [0, 0]);
const option = (select, value, label) => select.add(new Option(label, value));
const esc = value => String(value ?? "—").replace(/[&<>"']/g, char => (
  {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]
));

function table(target, headers, rows) {
  $(target).innerHTML = rows.length
    ? "<table><thead><tr>" + headers.map(value => "<th scope='col'>" + esc(value) + "</th>").join("")
      + "</tr></thead><tbody>" + rows.map(row => "<tr>" + row.map(value => {
        const cell = Array.isArray(value) ? value : [value, ""];
        return "<td class='" + cell[1] + "'>" + esc(cell[0]) + "</td>";
      }).join("") + "</tr>").join("") + "</tbody></table>"
    : "<p>No records match the selection.</p>";
}

function cards(target, items) {
  $(target).innerHTML = items.map(([label, value, note, color = ""]) =>
    "<div class='kpi'><span>" + esc(label) + "</span><strong class='" + color + "'>" + esc(value)
      + "</strong><small>" + esc(note) + "</small></div>").join("");
}

function costView() {
  const project = $("project").value, period = $("period").value, category = $("category").value;
  const rows = data.fact_cost.filter(row => (!project || row.project_key === project)
    && row.period_key <= period && (!category || row.category_key === category));
  const [budget, actual] = total(rows), variance = actual - budget;
  const projects = data.dim_project.filter(item => !project || item.project_key === project);
  const projectCosts = projects.map(item => ({...item, costs: total(rows.filter(row => row.project_key === item.project_key))}))
    .filter(item => rows.some(row => row.project_key === item.project_key));
  cards("cost-kpis", [
    ["Budget", cash(budget), "Approved planning lines"],
    ["Actual spend", cash(actual), "Posted job ledger entries"],
    ["Cost variance", signed(variance), pct(variance, budget) + " of budget", style(variance)],
    ["Projects over budget", projectCosts.filter(item => item.costs[1] > item.costs[0]).length + " / " + projectCosts.length,
      "Within selected filters"],
  ]);
  const periods = data.dim_period.filter(item => item.period_key <= period);
  const amounts = periods.map(item => total(rows.filter(row => row.period_key === item.period_key)));
  const max = Math.max(1, ...amounts.flat().map(Math.abs));
  $("trend").innerHTML = periods.map((item, index) => {
    const [planned, posted] = amounts[index];
    const label = item.period_label + " · Budget " + cash(planned) + " · Actual " + cash(posted);
    return "<div class='month' role='img' title='" + esc(label) + "' aria-label='" + esc(label)
      + "'><div class='bars'>" + [planned, posted].map(value => "<div class='bar' style='height:"
      + Math.round(Math.abs(value) / max * 92) + "px;" + (value < 0 ? "opacity:.45;" : "") + "'></div>").join("")
      + "</div><span>" + esc(item.period_label.split(" ")[0]) + "</span></div>";
  }).join("");
  const costCells = ([planned, posted]) => [cash(planned), cash(posted), [signed(posted - planned), style(posted - planned)]];
  table("breakdown", ["Cost type", "Budget", "Actual", "Variance"], data.dim_category
    .filter(item => !category || item.category_key === category)
    .map(item => [item.category_name, ...costCells(total(rows.filter(row => row.category_key === item.category_key)))]));
  table("project-table", ["Project", "Manager", "Budget", "Actual", "Variance", "Variance %"],
    projectCosts.sort((a,b) => (b.costs[1]-b.costs[0])-(a.costs[1]-a.costs[0]))
    .map(item => [item.project_name, item.manager, ...costCells(item.costs),
      pct(item.costs[1] - item.costs[0], item.costs[0])]));
}

function qualityView() {
  const run = data.refresh_run.find(row => String(row.run_id) === $("run").value);
  if (!run) return;
  cards("quality-kpis", [
    ["Run status", run.status, "Run " + run.run_id],
    ["Source rows", run.source_rows ?? "—", "Budget and actual entries"],
    ["Accepted rows", run.accepted_rows ?? "—", "Included in reporting"],
    ["Quarantined", run.rejected_rows ?? "—", "Held for correction"],
  ]);
  table("run-table", ["Run", "Finished (UTC)", "Status", "Fact rows"], data.refresh_run.map(item =>
    [item.run_id, item.finished_utc?.replace("T"," ").slice(0,19), item.status, item.fact_rows]));
  $("run-detail").textContent = run.detail ?? "";
  table("exceptions", ["Source", "Row", "Entry", "Failure rule"], data.dq_exception
    .filter(item => item.run_id === run.run_id).sort((a,b) => a.scenario.localeCompare(b.scenario) || a.source_row-b.source_row)
    .map(item => [item.scenario, item.source_row, item.entry_id || "—", item.rule]));
}

data.dim_project.forEach(item => option($("project"), item.project_key, item.project_name));
data.dim_period.forEach(item => option($("period"), item.period_key, item.period_label));
$("period").value = data.dim_period.at(-1).period_key;
data.dim_category.forEach(item => option($("category"), item.category_key, item.category_name));
data.refresh_run.forEach(item => option($("run"), item.run_id, "Run " + item.run_id));
["project","period","category"].forEach(id => $(id).addEventListener("change", costView));
$("run").addEventListener("change", qualityView);
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll("[data-view]").forEach(item => {
    item.setAttribute("aria-pressed", String(item === button));
    $(item.dataset.view).hidden = item !== button;
  });
}));
costView();
qualityView();
