/* Shared Chart.js styling for EECMS analytics/dashboard pages.
   Expects Chart.js 4.x to be loaded before this file. */

const palette = {
    primary: "#4a1b1b", accent: "#C65353", soft: "#E5B4B4",
    success: "#10B981", warning: "#F59E0B", danger: "#EF4444", info: "#3B82F6",
};

const chartFont = "'Inter', 'Poppins', sans-serif";

const tooltipStyle = {
    backgroundColor: "#4a1b1b",
    titleColor: "#ffffff",
    titleFont: { family: chartFont, weight: "600" },
    bodyFont: { family: chartFont, size: 12 },
    padding: 10,
    cornerRadius: 10,
    displayColors: false,
};

const axisGrid = { color: "rgba(74, 27, 27, 0.06)", drawTicks: false };
const axisBorder = { display: false };

function labelSeries(rows) { return rows.map(r => r.label); }
function valueSeries(rows) { return rows.map(r => r.value); }

/* Gradient from the accent (top) to dark maroon (bottom). */
function barGradient(el) {
    const grad = el.getContext("2d").createLinearGradient(0, 0, 0, 220);
    grad.addColorStop(0, "#C65353");
    grad.addColorStop(1, "#7F1D1D");
    return grad;
}

/* Faint accent area fill for line charts. */
function lineGradient(el) {
    const grad = el.getContext("2d").createLinearGradient(0, 0, 0, 320);
    grad.addColorStop(0, "rgba(198, 83, 83, 0.32)");
    grad.addColorStop(1, "rgba(198, 83, 83, 0.01)");
    return grad;
}

/* Uniform dashboard style for bar / line charts. */
function renderChart(id, type, labels, data, color, extraOptions) {
    const el = document.getElementById(id);
    if (!el) return;
    const extra = extraOptions || {};
    const horizontal = extra.indexAxis === "y";
    const isBar = type === "bar";
    const isLine = type === "line";
    const dataset = {
        label: "Count",
        data,
        borderRadius: 8,
        borderSkipped: false,
        barPercentage: 0.6,
        categoryPercentage: 0.8,
    };
    if (isBar) {
        dataset.backgroundColor = barGradient(el);
    } else if (isLine) {
        dataset.borderColor = color || palette.accent;
        dataset.backgroundColor = lineGradient(el);
        dataset.fill = true;
        dataset.tension = 0.42;
        dataset.borderWidth = 3;
        dataset.pointBackgroundColor = "#ffffff";
        dataset.pointBorderColor = color || palette.accent;
        dataset.pointBorderWidth = 2.5;
        dataset.pointRadius = 4;
        dataset.pointHoverRadius = 6;
    } else {
        dataset.backgroundColor = color;
        dataset.borderColor = color;
    }
    const scales = horizontal
        ? {
            y: { grid: { display: false }, border: axisBorder, ticks: { font: { family: chartFont } } },
            x: { beginAtZero: true, grid: axisGrid, border: axisBorder, ticks: { font: { family: chartFont } } },
        }
        : {
            y: { beginAtZero: true, grid: axisGrid, border: axisBorder, ticks: { font: { family: chartFont } } },
            x: { grid: { display: false }, border: axisBorder, ticks: { font: { family: chartFont } } },
        };
    const options = Object.assign({
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: tooltipStyle },
        scales,
    }, extra);
    new Chart(el, { type, data: { labels, datasets: [dataset] }, options });
}

/* Doughnut / pie charts with white rings and a center total. */
function renderDoughnut(id, labels, values, colors, chartType) {
    const el = document.getElementById(id);
    if (!el) return;
    const centerText = {
        id: "centerText",
        afterDatasetsDraw(chart) {
            const meta = chart.getDatasetMeta(0);
            if (!meta.data || !meta.data.length) return;
            const { ctx, chartArea: { left, top, right, bottom } } = chart;
            const x = (left + right) / 2;
            const y = (top + bottom) / 2;
            const total = chart.data.datasets[0].data.reduce((a, b) => a + b, 0);
            ctx.save();
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.font = "700 24px Inter, Poppins, sans-serif";
            ctx.fillStyle = "#1F2937";
            ctx.fillText(String(total), x, y - 9);
            ctx.font = "600 11px Inter, Poppins, sans-serif";
            ctx.fillStyle = "#6B7280";
            ctx.fillText("total", x, y + 14);
            ctx.restore();
        },
    };
    new Chart(el, {
        type: chartType || "doughnut",
        data: { labels, datasets: [{ data: values, backgroundColor: colors, borderWidth: 4, borderColor: "#ffffff", hoverOffset: 8, borderRadius: 4 }] },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: chartType === "pie" ? undefined : "70%",
            layout: { padding: 8 },
            plugins: { legend: { display: false }, tooltip: tooltipStyle },
        },
        plugins: [centerText],
    });
}
