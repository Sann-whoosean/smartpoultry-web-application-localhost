let suhu = 0, kelembaban = 0, amonia = 0, lux = 0;
let lastFan = 0, lastLamp = 0;
let alertTimeout = null;

const $ = id => document.getElementById(id);

function toggleDevice(device) {
    const mode = (device === 'fan') ? $("fan-mode").value : $("lamp-mode").value;
    if (mode !== 'manual') { 
        alert("Tombol hanya bisa dipakai di mode Manual"); 
        return; 
    }
    const currentStatus = (device === 'fan') ? lastFan : lastLamp;
    const newStatus = currentStatus === 1 ? 0 : 1;
    sendAllStatus(device, newStatus);
}

function setStatus(device, on) {
    const el = document.getElementById(`${device}-status`);
    if (el) {
        el.textContent = on ? "ON" : "OFF";
        el.style.color = on ? "green" : "red";
    }
    if (device === 'fan') lastFan = on ? 1 : 0;
    if (device === 'lamp') lastLamp = on ? 1 : 0;
}

async function sendAllStatus(changedDevice = null, changedValue = null) {
    if (changedDevice) {
        if (changedDevice === 'lamp') lastLamp = changedValue;
        if (changedDevice === 'fan') lastFan = changedValue;
    }
    const lampMode = $("lamp-mode").value;
    const fanMode = $("fan-mode").value;
    const payload = {
        lampu: lastLamp,
        blower: lastFan,
        lampconfig: lampMode === 'manual' ? 0 : lampMode === 'auto' ? 1 : 2,
        blowerconfig: fanMode === 'manual' ? 3 : 4,
        h_on: Number($("lamp-start").value.split(":")[0]),
        m_on: Number($("lamp-start").value.split(":")[1]),
        h_off: Number($("lamp-end").value.split(":")[0]),
        m_off: Number($("lamp-end").value.split(":")[1])
    };
    try {
        const res = await fetch("/update_status", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const result = await res.json();
        console.log("💡 Semua status dikirim:", result);
        setStatus("lamp", lastLamp);
        setStatus("fan", lastFan);
    } catch(err) { 
        console.error("Gagal kirim status:", err); 
    }
}

async function getData() {
    try {
        const res = await fetch("/sensor_data");
        const dataArr = await res.json();
        if (dataArr.length === 0) return;

        const latest = dataArr[dataArr.length-1];
        suhu = Number(latest.temperature ?? 0);
        kelembaban = Number(latest.humidity ?? 0);
        amonia = Number(latest.ammonia ?? 0);
        lux = Number(latest.lux ?? 0);

        $("temperature").textContent = `${suhu} °C`;
        $("humidity").textContent = `${kelembaban} %`;
        $("ammonia").textContent = `${amonia} ppm`;
        $("lightValue").textContent = `${lux} lux`;

        if (amonia > 50) showAlert("⚠️ Amonia tinggi! Mohon cek ventilasi.");


    } catch(err){ 
        console.error(err); 
    }
}

async function loadLastData() {
    try {
        const res = await fetch("/sensor_data");
        const data = await res.json();
        const table = $("last-data-table");
        table.innerHTML = `<tr>
            <th>Waktu</th><th>Suhu (°C)</th><th>Kelembaban (%)</th><th>Amonia (ppm)</th><th>Lux</th>
        </tr>`;
        data.forEach(d=>{
            table.innerHTML+=`<tr>
                <td>${d.created_at}</td>
                <td>${d.temperature}</td>
                <td>${d.humidity}</td>
                <td>${d.ammonia}</td>
                <td>${d.lux}</td>
            </tr>`;
        });
    } catch(err){ console.error(err); }
}

function showAlert(msg){
    const alertBox = $("alert");
    if(!alertBox) return;
    alertBox.textContent = msg;
    alertBox.classList.add('show');
    if(alertTimeout) clearTimeout(alertTimeout);
    alertTimeout = setTimeout(()=>{
        alertBox.classList.remove('show'); 
        alertBox.textContent="";
    }, 3000);
}

function onFanModeChange(){ sendAllStatus(); }
function onLampModeChange(){
    $("lamp-schedule-box").style.display = $("lamp-mode").value==='schedule'?'block':'none';
    sendAllStatus();
}

$("btn-refresh").addEventListener("click", async ()=>{
    await getData();
    await loadLastData();
    sendAllStatus();
});

$("btn-mode").addEventListener("click", ()=>{
    document.body.classList.toggle("dark");
    $("btn-mode").textContent = document.body.classList.contains("dark") ? 
        "☀️ Mode Terang" : "🌙 Mode Gelap";
});

document.addEventListener('DOMContentLoaded',()=>{
    onFanModeChange();
    onLampModeChange();
    getData();
    loadLastData();
    setInterval(getData,5000);
    setInterval(loadLastData,30000);
});
