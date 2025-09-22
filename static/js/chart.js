let tempChart, humChart, ammoniaChart;

// Fungsi load chart dari data Flask
async function loadCharts() {
    try {
        const res = await fetch("/sensor_data");
        const data = await res.json();
        if (data.length === 0) return;

        const labels = data.map(d => d.created_at);
        const tempData = data.map(d => d.temperature);
        const humData = data.map(d => d.humidity);
        const ammoniaData = data.map(d => d.ammonia);

        // Hapus chart lama jika ada
        if(tempChart) tempChart.destroy();
        if(humChart) humChart.destroy();
        if(ammoniaChart) ammoniaChart.destroy();

        const createLineChart = (ctx, label, data, color) => new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: label,
                    data: data,
                    borderColor: color,
                    backgroundColor: 'rgba(0,0,0,0)',
                    fill: false,
                    tension: 0.3
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: true }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });

        tempChart = createLineChart(document.getElementById('chart-temp'), 'Suhu (°C)', tempData, 'red');
        humChart = createLineChart(document.getElementById('chart-hum'), 'Kelembaban (%)', humData, 'blue');
        ammoniaChart = createLineChart(document.getElementById('chart-ammonia'), 'Amonia (ppm)', ammoniaData, 'green');

    } catch (err) {
        console.error("Gagal load chart:", err);
    }
}

// Panggil saat DOM siap
document.addEventListener('DOMContentLoaded', function() {
    loadCharts();
    // Update chart tiap 30 detik
    setInterval(loadCharts, 30000);
});
