/** Página de detalle: re-análisis de ballenas vía API */

function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
}

function renderFindings(findings) {
    const container = document.getElementById("whale-results");
    if (!container) return;

    if (!findings || findings.length === 0) {
        container.innerHTML = `<div class="empty-state compact"><p>No se detectaron ballenas con los umbrales actuales.</p></div>`;
        return;
    }

    container.innerHTML = `
        <p class="panel-sub">${findings.length} hallazgos detectados</p>
        <div class="whale-findings-list">
            ${findings
                .map((f) => {
                    const mega = f.size >= 50000 ? "whale-mega" : "";
                    return `
                        <article class="whale-finding ${mega}">
                            <div class="whale-finding-top">
                                <span class="finding-type">${escapeHtml(f.type)}</span>
                                <span class="whale-amount">${escapeHtml(f.size_fmt)}</span>
                            </div>
                            <p class="finding-label">${escapeHtml(f.label)}</p>
                            <p class="muted">${escapeHtml(f.market)}</p>
                            ${f.trader || f.wallet ? `<p class="whale-trader">${escapeHtml(f.trader || f.wallet)}</p>` : ""}
                        </article>
                    `;
                })
                .join("")}
        </div>
    `;
}

async function reanalyze() {
    const slug = window.EVENT_SLUG;
    if (!slug) return;

    const section = document.getElementById("whale-analysis");
    section?.classList.add("is-loading");

    const payload = {
        min_order: Number(document.getElementById("min-order")?.value || 5000),
        min_trade: Number(document.getElementById("min-trade")?.value || 5000),
        min_position: Number(document.getElementById("min-position")?.value || 20000),
    };

    try {
        const res = await fetch(`/api/event/${slug}/whales`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await res.json();
        renderFindings(data.whale_findings);
    } catch (err) {
        console.error("Error reanalizando ballenas", err);
    } finally {
        section?.classList.remove("is-loading");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("reanalyze-btn")?.addEventListener("click", reanalyze);
});
