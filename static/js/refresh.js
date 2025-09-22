document.getElementById("btn-refresh").addEventListener("click", async () => {
    console.log("🔄 Refreshing data...");
    try {
      let response = await fetch("php/get_data.php");
      let data = await response.json();

      tempChart.data.labels = data.map(d => d.timestamp);
      tempChart.data.datasets[0].data = data.map(d => d.temperature);
      tempChart.update();

      console.log("✅ Data berhasil diperbarui!");
    } catch (err) {
      console.error("❌ Gagal refresh data:", err);
      alert("Gagal mengambil data.");
    }
  });