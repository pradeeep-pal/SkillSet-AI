document.addEventListener("DOMContentLoaded", function () {
  const alerts = document.querySelectorAll(".alert.auto-dismiss");
  alerts.forEach((alert) => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }, 4500);
  });
});

function renderSkillBarChart(canvasId, labels, values) {
  const ctx = document.getElementById(canvasId);
  if (!ctx || typeof Chart === "undefined") return;
  new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [{
        label: "Proficiency (%)",
        data: values,
        backgroundColor: "rgba(37, 99, 235, 0.85)",
        borderRadius: 8,
        maxBarThickness: 38,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, max: 100, grid: { color: "#e2e8f0" } },
        x: { grid: { display: false } },
      },
      plugins: { legend: { display: false } },
    },
  });
}
