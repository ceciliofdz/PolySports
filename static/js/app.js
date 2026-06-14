/** Utilidades globales de la app */

function updateTimestamp() {
    const el = document.getElementById("last-updated");
    if (!el) return;
    const now = new Date();
    el.textContent = `Actualizado ${now.toLocaleTimeString("es-ES")}`;
}

document.addEventListener("DOMContentLoaded", () => {
    updateTimestamp();

    const refreshBtn = document.getElementById("refresh-btn");
    if (refreshBtn) {
        refreshBtn.addEventListener("click", () => window.location.reload());
    }
});
