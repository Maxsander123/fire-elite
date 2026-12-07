// Gemeinsame Diagramm-Helfer für Dashboard und Statistiken (Chart.js).
// Text- und Gitterfarben kommen aus dem aktiven Farbschema (hell/dunkel).
(function () {
  var css = getComputedStyle(document.documentElement);
  var TEXT = css.getPropertyValue("--text").trim();
  var MUTED = css.getPropertyValue("--text-muted").trim();
  var GRID = css.getPropertyValue("--border").trim();
  // Akzentfarbe aus dem Profil (Balken, erstes Tortenstück)
  var ACCENT = css.getPropertyValue("--accent-heat").trim() || "#e0512f";

  // Im Ausdruck/PDF immer helles Papier: dunkle Schrift, helles Gitter
  var PRINT = { text: "#1d2026", muted: "#5f6570", grid: "#d9dce1" };
  var SCREEN = { text: TEXT, muted: MUTED, grid: GRID };
  var charts = [];

  function applyColors(chart, c) {
    var o = chart.options;
    if (o.plugins && o.plugins.legend && o.plugins.legend.labels) o.plugins.legend.labels.color = c.text;
    Object.keys(o.scales || {}).forEach(function (k) {
      var axis = o.scales[k];
      if (axis.ticks) axis.ticks.color = c.muted;
      if (axis.grid) axis.grid.color = c.grid;
    });
    chart.update("none");
  }

  window.addEventListener("beforeprint", function () {
    charts.forEach(function (ch) { applyColors(ch, PRINT); ch.resize(); });
  });
  window.addEventListener("afterprint", function () {
    charts.forEach(function (ch) { applyColors(ch, SCREEN); ch.resize(); });
  });

  // Tortenfarben: Akzentfarbe zuerst, dann feste Farben. Die feste Farbe, die der
  // Akzentfarbe ähnelt, fällt weg, damit zwei Stücke nicht gleich aussehen.
  var BASE = {
    orange: "#e0512f", gruen: "#3fb950", blau: "#58a6ff", gelb: "#f0b429", lila: "#a371f7",
    pink: "#f778ba", petrol: "#39c5cf", hellorange: "#ff8c42", grau: "#8b909c", dunkelgrau: "#6e7681",
  };
  var accentName = document.documentElement.getAttribute("data-accent") || "orange";
  var PALETTE = [ACCENT].concat(Object.keys(BASE).filter(function (k) {
    return k !== accentName && k !== "orange";
  }).map(function (k) { return BASE[k]; }));

  window.pieChart = function (canvasId, items) {
    var el = document.getElementById(canvasId);
    if (!el || !items || !items.length) return;
    charts.push(new Chart(el, {
      type: "pie",
      data: {
        labels: items.map(function (i) { return i.label; }),
        datasets: [{ data: items.map(function (i) { return i.count; }), backgroundColor: PALETTE }],
      },
      options: {
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { color: TEXT, boxWidth: 12, font: { size: 11 } } },
          tooltip: {
            callbacks: {
              label: function (ctx) {
                var item = items[ctx.dataIndex];
                return item.label + ": " + item.count + " (" + item.pct + "%)";
              },
            },
          },
        },
      },
    }));
  };

  // Gestapelte Balken (Issue #42): items = [{label, <key>: Wert, …}], series = [{key, label}]
  window.stackedBarChart = function (canvasId, items, series, opts) {
    opts = opts || {};
    var el = document.getElementById(canvasId);
    if (!el || !items || !items.length) return;
    charts.push(new Chart(el, {
      type: "bar",
      data: {
        labels: items.map(function (i) { return i.label; }),
        datasets: series.map(function (s, n) {
          return { label: s.label, data: items.map(function (i) { return i[s.key]; }), backgroundColor: PALETTE[n] };
        }),
      },
      options: {
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { color: TEXT, boxWidth: 12, font: { size: 11 } } },
          tooltip: opts.unit ? {
            callbacks: { label: function (ctx) { return ctx.dataset.label + ": " + ctx.formattedValue + " " + opts.unit; } },
          } : {},
        },
        scales: {
          x: { stacked: true, ticks: { color: MUTED }, grid: { color: GRID } },
          y: { stacked: true, beginAtZero: true, ticks: { color: MUTED }, grid: { color: GRID } },
        },
      },
    }));
  };

  // opts.unit: Einheit im Tooltip (z.B. "min"), opts.horizontal: Balken quer
  window.barChart = function (canvasId, items, opts) {
    opts = opts || {};
    var el = document.getElementById(canvasId);
    if (!el || !items || !items.length) return;
    var valueAxis = { ticks: { color: MUTED, precision: 0 }, grid: { color: GRID }, beginAtZero: true };
    var labelAxis = { ticks: { color: MUTED }, grid: { color: GRID } };
    charts.push(new Chart(el, {
      type: "bar",
      data: {
        labels: items.map(function (i) { return i.label; }),
        datasets: [{ data: items.map(function (i) { return i.count; }), backgroundColor: ACCENT }],
      },
      options: {
        maintainAspectRatio: false,
        indexAxis: opts.horizontal ? "y" : "x",
        plugins: {
          legend: { display: false },
          tooltip: opts.unit ? {
            callbacks: { label: function (ctx) { return ctx.formattedValue + " " + opts.unit; } },
          } : {},
        },
        scales: opts.horizontal ? { x: valueAxis, y: labelAxis } : { x: labelAxis, y: valueAxis },
      },
    }));
  };
})();
