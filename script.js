const usuarioActual = "Joaco.pta";
const servidorUrl = "http://127.0.0.1:8000";

// Cargar estado de la cuenta
async function cargarEstado() {
    try {
        const respuesta = await fetch(`${servidorUrl}/estado-usuario/${usuarioActual}`);
        const datos = await respuesta.json();
        document.getElementById("user-panel").innerHTML = `
            <span>👤 Cuenta: <b>${datos.usuario}</b> (${datos.plan})</span>
            <span>Consultas disponibles esta semana: <b>${datos.restantes} / 300</b></span>
        `;
    } catch (e) {
        document.getElementById("user-panel").innerHTML = "<span>⚠️ Servidor local desconectado</span>";
    }
}

// Ejecutar la búsqueda en el backend de FastAPI
async function ejecutarBusquedaNeta() {
    const query = document.getElementById("input-search").value;
    const cajaResultados = document.getElementById("resultados-box");
    
    if (!query) return;
    cajaResultados.innerHTML = "<p style='color:#9aa0a6;'>Buscando en Neta...</p>";

    try {
        const respuesta = await fetch(`${servidorUrl}/buscar?q=${query}&usuario_id=${usuarioActual}`);
        if (respuesta.status === 403) {
            cajaResultados.innerHTML = "<p style='color:#ff4444;'>❌ Límite semanal alcanzado.</p>";
            return;
        }
        const datos = await respuesta.json();
        cajaResultados.innerHTML = "";

        // Cuadro verde de la IA
        if (datos.respuesta_inteligente) {
            const divIA = document.createElement("div");
            divIA.style.background = "#00ff881a";
            divIA.style.border = "1px solid #00ff88";
            divIA.style.padding = "16px";
            divIA.style.borderRadius = "12px";
            divIA.style.marginBottom = "20px";
            divIA.innerHTML = `
                <h4 style="color:#00ff88; margin:0 0 6px 0;">🤖 Neta-IA:</h4>
                <p style="margin:0; font-size:15px; line-height:1.4;">${datos.respuesta_inteligente}</p>
            `;
            cajaResultados.appendChild(divIA);
        }

        // Links tradicionales
        if (datos.resultados.length > 0) {
            datos.resultados.forEach(res => {
                const item = document.createElement("div");
                item.className = "resultado-item";
                item.innerHTML = `
                    <h3><a href="${res.url}" target="_blank">${res.titulo}</a></h3>
                    <p>${res.url}</p>
                `;
                cajaResultados.appendChild(item);
            });
        } else if (!datos.respuesta_inteligente) {
            cajaResultados.innerHTML = "<p style='color:#9aa0a6;'>No hay coincidencias en Neta.</p>";
        }
        
        cargarEstado();
    } catch (err) {
        cajaResultados.innerHTML = "<p style='color:#ff4444;'>Error: El servidor local main.py está apagado.</p>";
    }
}

// Escuchador seguro para el botón de la lupa
document.getElementById("btn-lupa").addEventListener("click", ejecutarBusquedaNeta);

// Escuchador seguro para la tecla Enter
document.getElementById("input-search").addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        ejecutarBusquedaNeta();
    }
});

// Fondos de pantalla interactivos
let fondos = [
    "linear-gradient(135deg, #062b1b 0%, #0d0e12 100%)",
    "linear-gradient(135deg, #1b062b 0%, #0d0e12 100%)",
    "linear-gradient(135deg, #061e2b 0%, #0d0e12 100%)",
    "linear-gradient(135deg, #2b0606 0%, #0d0e12 100%)"
];
let indiceFondo = 0;
function cambiarFondoFicticio() {
    indiceFondo = (indiceFondo + 1) % fondos.length;
    document.body.style.background = fondos[indiceFondo];
}

// Iniciar al cargar
cargarEstado();
