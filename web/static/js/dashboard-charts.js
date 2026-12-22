(function () {
  var charts = [];

  function isDarkMode() {
    return document.documentElement.classList.contains("dark");
  }

  function isRtl() {
    return document.documentElement.getAttribute("dir") === "rtl";
  }

  function getPalette() {
    var dark = isDarkMode();
    return {
      text: dark ? "#f4f4f5" : "#111111",
      muted: dark ? "#a1a1aa" : "#5c5c66",
      grid: dark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.06)",
      tooltipBg: dark ? "#1c1c1e" : "#111111",
      tooltipText: "#ffffff",
      primary: "#f9a400",
      fontFamily:
        document.documentElement.getAttribute("lang") === "fa"
          ? '"dana-3", "dana-p", "Vazirmatn", system-ui, sans-serif'
          : '"DM Sans", "Vazirmatn", system-ui, sans-serif',
    };
  }

  function destroyCharts() {
    while (charts.length) {
      charts.pop().destroy();
    }
  }

  function renderCharts(data) {
    if (!window.Chart || !data) return;
    destroyCharts();

    var p = getPalette();
    window.Chart.defaults.font.family = p.fontFamily;
    window.Chart.defaults.color = p.muted;

    var baseTooltip = {
      backgroundColor: p.tooltipBg,
      titleColor: p.tooltipText,
      bodyColor: p.tooltipText,
      padding: 10,
      cornerRadius: 10,
      rtl: isRtl(),
    };

    // 1. Pipeline by Stage (Bar)
    var pipelineEl = document.getElementById("chart-pipeline");
    if (pipelineEl && data.pipeline) {
      var pipelineUrl = pipelineEl.getAttribute("data-href") || "/sales/";
      charts.push(
        new window.Chart(pipelineEl, {
          type: "bar",
          data: {
            labels: data.pipeline.labels,
            datasets: [
              {
                label: data.currency_label || "Amount",
                data: data.pipeline.amounts,
                backgroundColor: [
                  "rgba(249, 164, 0, 0.85)",
                  "rgba(59, 130, 246, 0.82)",
                  "rgba(139, 92, 246, 0.82)",
                  "rgba(22, 163, 74, 0.85)",
                  "rgba(220, 38, 38, 0.8)",
                ],
                borderRadius: 10,
                borderSkipped: false,
                maxBarThickness: 46,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 650, easing: "easeOutQuart" },
            onClick: function () {
              window.location.href = pipelineUrl;
            },
            plugins: {
              legend: { display: false },
              tooltip: Object.assign({}, baseTooltip, {
                callbacks: {
                  label: function (ctx) {
                    var count = data.pipeline.counts[ctx.dataIndex] || 0;
                    var formatted = new Intl.NumberFormat("en-US", {
                      style: "currency",
                      currency: "USD",
                      maximumFractionDigits: 0,
                    }).format(ctx.parsed.y || 0);
                    return formatted + " (" + count + " " + (data.deals_label || "Deals") + ")";
                  },
                },
              }),
            },
            scales: {
              x: {
                grid: { display: false },
                ticks: { color: p.muted },
              },
              y: {
                beginAtZero: true,
                grid: { color: p.grid },
                ticks: {
                  color: p.muted,
                  callback: function (value) {
                    return "$" + Number(value).toLocaleString("en-US");
                  },
                },
              },
            },
          },
        })
      );
    }

    // 2. Leads by Status (Doughnut)
    var leadsEl = document.getElementById("chart-leads");
    if (leadsEl && data.leads) {
      var leadsUrl = leadsEl.getAttribute("data-href") || "/leads/";
      charts.push(
        new window.Chart(leadsEl, {
          type: "doughnut",
          data: {
            labels: data.leads.labels,
            datasets: [
              {
                data: data.leads.counts,
                backgroundColor: [
                  "#3b82f6",
                  "#f9a400",
                  "#8b5cf6",
                  "#94a3b8",
                  "#16a34a",
                ],
                borderWidth: 2,
                borderColor: isDarkMode() ? "#242427" : "#ffffff",
                hoverOffset: 8,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "62%",
            animation: { duration: 700, easing: "easeOutQuart" },
            onClick: function (_evt, elements) {
              if (!elements.length) return;
              var key = data.leads.keys[elements[0].index];
              if (key) {
                window.location.href = leadsUrl + "?status=" + encodeURIComponent(key);
              }
            },
            plugins: {
              legend: {
                position: "bottom",
                rtl: isRtl(),
                labels: {
                  color: p.text,
                  usePointStyle: true,
                  padding: 14,
                  boxWidth: 8,
                },
              },
              tooltip: baseTooltip,
            },
          },
        })
      );
    }

    // 3. Tasks by Status (Bar)
    var tasksEl = document.getElementById("chart-tasks");
    if (tasksEl && data.tasks) {
      var tasksUrl = tasksEl.getAttribute("data-href") || "/tasks/";
      charts.push(
        new window.Chart(tasksEl, {
          type: "doughnut",
          data: {
            labels: data.tasks.labels,
            datasets: [
              {
                data: data.tasks.counts,
                backgroundColor: ["#3b82f6", "#f9a400", "#16a34a", "#dc2626"],
                borderWidth: 2,
                borderColor: isDarkMode() ? "#242427" : "#ffffff",
                hoverOffset: 8,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "62%",
            animation: { duration: 700, easing: "easeOutQuart" },
            onClick: function (_evt, elements) {
              if (!elements.length) return;
              var key = data.tasks.keys[elements[0].index];
              if (key) {
                window.location.href = tasksUrl + "?status=" + encodeURIComponent(key);
              }
            },
            plugins: {
              legend: {
                position: "bottom",
                rtl: isRtl(),
                labels: {
                  color: p.text,
                  usePointStyle: true,
                  padding: 14,
                  boxWidth: 8,
                },
              },
              tooltip: baseTooltip,
            },
          },
        })
      );
    }

    // 4. Activities by Type (Horizontal Bar)
    var activitiesEl = document.getElementById("chart-activities");
    if (activitiesEl && data.activities) {
      var activitiesUrl = activitiesEl.getAttribute("data-href") || "/activities/";
      charts.push(
        new window.Chart(activitiesEl, {
          type: "bar",
          data: {
            labels: data.activities.labels,
            datasets: [
              {
                data: data.activities.counts,
                backgroundColor: "rgba(249, 164, 0, 0.85)",
                hoverBackgroundColor: "#e09300",
                borderRadius: 8,
                borderSkipped: false,
                maxBarThickness: 28,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: "y",
            animation: { duration: 650, easing: "easeOutQuart" },
            onClick: function (_evt, elements) {
              if (!elements.length) return;
              var key = data.activities.keys[elements[0].index];
              if (key) {
                window.location.href = activitiesUrl + "?type=" + encodeURIComponent(key);
              }
            },
            plugins: {
              legend: { display: false },
              tooltip: baseTooltip,
            },
            scales: {
              x: {
                beginAtZero: true,
                ticks: { precision: 0, color: p.muted },
                grid: { color: p.grid },
              },
              y: {
                grid: { display: false },
                ticks: { color: p.text },
              },
            },
          },
        })
      );
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var dataEl = document.getElementById("zeno-chart-data");
    if (!dataEl) return;

    var chartData = null;
    try {
      chartData = JSON.parse(dataEl.textContent || "{}");
    } catch (_err) {
      return;
    }

    renderCharts(chartData);

    // Re-render smoothly when theme changes
    var observer = new MutationObserver(function () {
      renderCharts(chartData);
    });
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    });
  });
})();
