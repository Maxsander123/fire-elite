// Gemeinsame Diagramm-Helfer für Dashboard und Statistiken (Chart.js).
// Text- und Gitterfarben kommen aus dem aktiven Farbschema (hell/dunkel).
(function () {
  var css = getComputedStyle(document.documentElement);
  var TEXT = css.getPropertyValue("--text").trim();
  var MUTED = css.getPropertyValue("--text-muted").trim();
  var GRID = css.getPropertyValue("--border").trim();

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

  var PALETTE = [
    "#e0512f", "#3fb950", "#58a6ff", "#f0b429", "#a371f7",
    "#f778ba", "#39c5cf", "#ff8c42", "#8b909c", "#6e7681",
  ];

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
        datasets: [{ data: items.map(function (i) { return i.count; }), backgroundColor: "#e0512f" }],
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
