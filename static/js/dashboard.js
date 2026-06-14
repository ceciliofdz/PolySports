/** Dashboard: auto-refresh del panel de ballenas */

const WHALE_REFRESH_MS = 60_000;

function renderWhaleFeed(trades) {
    const feed = document.getElementById("whale-feed");
    const stat = document.getElementById("stat-whales");
    if (!feed) return;

    if (!trades || trades.length === 0) {
        feed.innerHTML = `<div class="empty-state compact"><p>No hay trades grandes recientes.</p></div>`;
        if (stat) stat.textContent = "0";
        return;
    }

    if (stat) stat.textContent = String(trades.length);

    feed.innerHTML = trades
        .map((trade) => {
            const mega = trade.cash_value >= 50000 ? "whale-mega" : "";
            const sideClass = (trade.side || "").toLowerCase() === "buy" ? "side-buy" : "side-sell";
            const link = trade.event_slug
                ? `<a href="/event/${trade.event_slug}">${escapeHtml(trade.title)}</a>`
                : escapeHtml(trade.title);

            return `
                <article class="whale-item ${mega}">
                    <div class="whale-item-head">
                        <span class="${sideClass}">${escapeHtml(trade.side)}</span>
                        <span class="whale-amount">${escapeHtml(trade.cash_value_fmt)}</span>
                    </div>
                    <p class="whale-title">${link}</p>
                    <div class="whale-meta">
                        <span>${escapeHtml(trade.outcome)}</span>
                        <span>@ ${(trade.price * 100).toFixed(1)}¢</span>
                        <span>${escapeHtml(trade.time_ago)}</span>
                    </div>
                    <div class="whale-trader">${escapeHtml(trade.trader)}</div>
                </article>
            `;
        })
        .join("");
}

function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
}

async function refreshWhales() {
    const panel = document.getElementById("whales-panel");
    panel?.classList.add("is-loading");

    try {
        const res = await fetch("/api/whales");
        const data = await res.json();
        renderWhaleFeed(data.trades);
        if (typeof updateTimestamp === "function") updateTimestamp();
    } catch (err) {
        console.error("Error refrescando ballenas", err);
    } finally {
        panel?.classList.remove("is-loading");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const refreshWhalesBtn = document.getElementById("refresh-whales");
    refreshWhalesBtn?.addEventListener("click", refreshWhales);
    setInterval(refreshWhales, WHALE_REFRESH_MS);
});
