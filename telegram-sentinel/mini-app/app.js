const STORAGE_KEY = "sentinel_api_base";

function resolveApiBase() {
    const urlParam = new URLSearchParams(window.location.search).get("api");
    if (urlParam) {
        localStorage.setItem(STORAGE_KEY, urlParam);
        return urlParam;
    }
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) return saved;
    if (window.API_BASE) return window.API_BASE;
    const origin = window.location.origin;
    if (["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname)) {
        return "http://localhost:8020";
    }
    return origin;
}

const API_BASE = resolveApiBase();
const WS_URL = `${API_BASE.replace(/^http/, "ws")}/ws/alerts`;

const tabButtons = document.querySelectorAll(".tab-button");
const tabPanels = document.querySelectorAll(".tab-panel");
let ws;

const state = {
    stats: null,
    contacts: [],
    threats: [],
    settings: null,
};

tabButtons.forEach((btn) =>
    btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        tabButtons.forEach((b) => b.classList.remove("active"));
        tabPanels.forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(target).classList.add("active");
    })
);

function setLiveIndicator(text, ok) {
    const el = document.getElementById("live-indicator");
    el.textContent = text;
    el.className = ok ? "live ok" : "live fail";
}

function showToast(msg) {
    const toast = document.getElementById("toast");
    toast.textContent = msg;
    toast.classList.remove("hidden");
    setTimeout(() => toast.classList.add("hidden"), 3000);
}

async function fetchJson(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    if (!res.ok) throw new Error(`API ${res.status}`);
    return res.json();
}

function riskBadge(level) {
    const map = { low: "Низкий", medium: "Повышенный", high: "Высокий" };
    return map[level] || "Неизвестно";
}

function statusClass(status) {
    if (status === "danger") return "danger";
    if (status === "warning") return "warning";
    if (status === "blocked") return "blocked";
    return "safe";
}

function renderHero(stats) {
    const titles = {
        low: "Всё спокойно",
        medium: "Нужен контроль",
        high: "Высокий риск",
    };
    document.getElementById("risk-title").textContent = titles[stats.risk_level] || "—";
    document.getElementById("risk-subtitle").textContent = `Текущий уровень: ${riskBadge(stats.risk_level)}`;
    document.getElementById("hero-threats-hour").textContent = stats.threats_last_hour ?? "–";
    document.getElementById("hero-screen-time").textContent = stats.screen_time_minutes ?? "–";
}

function renderStats(stats) {
    const statsCards = document.getElementById("stats-cards");
    statsCards.innerHTML = `
        <div class="stat-card"><p>Сообщений сегодня</p><strong>${stats.messages_today}</strong></div>
        <div class="stat-card"><p>Активных контактов</p><strong>${stats.active_contacts}</strong></div>
        <div class="stat-card"><p>Угроз сегодня</p><strong>${stats.threats_today}</strong></div>
        <div class="stat-card"><p>Угроз за час</p><strong>${stats.threats_last_hour}</strong></div>
        <div class="stat-card"><p>Блокировок</p><strong>${stats.blocked_count}</strong></div>
        <div class="stat-card"><p>Экран, мин</p><strong>${stats.screen_time_minutes}</strong></div>
    `;

    const chart = document.getElementById("activity-chart");
    chart.innerHTML = "";
    const maxVal = Math.max(...stats.hourly_activity);
    stats.hours.forEach((hour, idx) => {
        const height = maxVal ? Math.round((stats.hourly_activity[idx] / maxVal) * 100) : 0;
        const bar = document.createElement("div");
        bar.className = "bar";
        bar.style.height = `${height}%`;
        bar.title = `${hour}:00 — ${stats.hourly_activity[idx]} сообщений`;
        chart.appendChild(bar);
    });

    const topWrap = document.getElementById("top-contacts");
    topWrap.innerHTML =
        stats.top_contacts
            ?.map(
                (c) => `
            <div class="top-item ${statusClass(c.status)}">
                <div>
                    <strong>${c.name}</strong>
                    <p>${c.phone || "номер не указан"} • ${c.country || "страна неизвестна"}</p>
                </div>
                <div class="badge ${statusClass(c.status)}">${c.threat_score} / 100</div>
            </div>`
            )
            .join("") || "<p>Данных пока нет</p>";
}

function renderContacts(contacts) {
    const container = document.getElementById("contacts-list");
    container.innerHTML = "";
    contacts.forEach((c) => {
        const div = document.createElement("div");
        div.className = `contact ${statusClass(c.status)}`;
        const signals = (c.signals || []).map((s) => `<span class="chip">${s}</span>`).join(" ");
        const aiBlock = c.ai_analysis
            ? `<div class="ai-analysis">🤖 AI анализ: ${c.ai_analysis.explanation || "нет данных"} (score: ${c.ai_analysis.score || 0})</div>`
            : "";
        div.innerHTML = `
            <div>
                <strong>${c.name}</strong>
                <p>${c.phone || "номер не указан"} • ${c.country || "страна неизвестна"}</p>
                <p class="muted">Сообщений сегодня: ${c.messages_today ?? 0}</p>
                <div class="signals">${signals || "<span class='muted'>Сигналов нет</span>"}</div>
                ${aiBlock}
            </div>
            <div class="actions">
                <div class="badge ${statusClass(c.status)}">${c.threat_score}/100</div>
                ${
                    c.status !== "blocked"
                        ? `<button data-id="${c.id}" class="block-btn">Заблокировать</button>`
                        : "<span>⛔️ Заблокирован</span>"
                }
            </div>
        `;
        container.appendChild(div);
    });

    container.querySelectorAll(".block-btn").forEach((btn) =>
        btn.addEventListener("click", async () => {
            const id = btn.dataset.id;
            await fetchJson(`/api/block/${id}`, { method: "POST" });
            showToast("Контакт заблокирован");
            await loadData();
        })
    );
}

function renderThreats(threats) {
    const list = document.getElementById("threats-list");
    list.innerHTML = threats
        .map(
            (t) => `
            <div class="threat">
                <div>
                    <strong>${t.contact_name}</strong>
                    <p>${t.reason}</p>
                </div>
                <small>${t.created_at}</small>
            </div>
        `
        )
        .join("");
    if (!threats.length) list.innerHTML = "<p>Угрозы не обнаружены.</p>";
}

function renderSettings(settings, aiStatus) {
    document.getElementById("monitoring-toggle").checked = settings.monitoring_enabled;
    document.getElementById("sensitivity").value = settings.sensitivity;
    document.getElementById("whitelist").value = (settings.whitelist || []).join(",");
    
    // Отображение статуса AI
    const aiStatusEl = document.getElementById("ai-status");
    if (aiStatusEl && aiStatus) {
        if (aiStatus.available && aiStatus.client_ready) {
            aiStatusEl.innerHTML = `<div style="color: #4caf50; padding: 8px; background: #e8f5e9; border-radius: 4px; margin-top: 10px;">
                ✅ <strong>AI анализ активен</strong><br>
                <small>${aiStatus.message}</small>
            </div>`;
        } else {
            aiStatusEl.innerHTML = `<div style="color: #ff9800; padding: 8px; background: #fff3e0; border-radius: 4px; margin-top: 10px;">
                ⚠️ <strong>AI анализ не настроен</strong><br>
                <small>${aiStatus.message || "Создайте файл backend/.env с OPENAI_API_KEY"}</small>
            </div>`;
        }
    }
}

async function saveSettings() {
    const body = {
        monitoring_enabled: document.getElementById("monitoring-toggle").checked,
        sensitivity: Number(document.getElementById("sensitivity").value),
        whitelist: document
            .getElementById("whitelist")
            .value.split(",")
            .map((v) => v.trim())
            .filter(Boolean),
    };
    await fetchJson("/api/settings", {
        method: "POST",
        body: JSON.stringify(body),
    });
    showToast("Настройки сохранены");
}

async function loadData() {
    const [stats, contacts, threats, settings, childCfg, childSt, aiStatus] = await Promise.all([
        fetchJson("/api/stats"),
        fetchJson("/api/contacts"),
        fetchJson("/api/threats"),
        fetchJson("/api/settings"),
        fetchJson("/api/child/config"),
        fetchJson("/api/child/status"),
        fetchJson("/api/ai/status").catch(() => ({ available: false, message: "Не удалось проверить статус" })),
    ]);
    state.stats = stats;
    state.contacts = contacts;
    state.threats = threats;
    state.settings = settings;
    state.childCfg = childCfg;
    state.childStatus = childSt;
    state.aiStatus = aiStatus;

    renderHero(stats);
    renderStats(stats);
    renderContacts(contacts);
    renderThreats(threats);
    renderSettings(settings, aiStatus);
    renderChild(childCfg, childSt);
}

function connectWS() {
    if (ws) ws.close();
    ws = new WebSocket(WS_URL);
    ws.onopen = () => setLiveIndicator("WS: online", true);
    ws.onclose = () => {
        setLiveIndicator("WS: offline", false);
        setTimeout(connectWS, 2000);
    };
    ws.onmessage = async (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data?.type === "threat") {
                showToast(`Новая угроза: ${data.data.contact_name}`);
                await loadData();
            }
        } catch (e) {
            console.error(e);
        }
    };
}

document.getElementById("save-settings").addEventListener("click", saveSettings);
document.getElementById("refresh-btn").addEventListener("click", loadData);

loadData().catch((err) => console.error(err));
connectWS();

// --- Child / forwarder controls --------------------------------------------
async function saveChild() {
    const body = {
        api_id: Number(document.getElementById("child-api-id").value) || null,
        api_hash: document.getElementById("child-api-hash").value || null,
        phone: document.getElementById("child-phone").value || null,
        history_limit: Number(document.getElementById("child-history").value) || 0,
    };
    await fetchJson("/api/child/config", { method: "POST", body: JSON.stringify(body) });
    showToast("Сохранено");
    await loadData();
}

async function childRequestCode() {
    await fetchJson("/api/child/request_code", { method: "POST" });
    showToast("Код запрошен, ждите SMS");
}

async function childConfirmCode() {
    const code = document.getElementById("child-code").value;
    if (!code) return showToast("Введите код");
    await fetchJson("/api/child/confirm_code", { method: "POST", body: JSON.stringify({ code }) });
    showToast("Код подтверждён, forwarder запущен");
    await loadData();
}

async function childStart() {
    await fetchJson("/api/child/start", { method: "POST" });
    showToast("Forwarder запущен");
    await loadData();
}

async function childStop() {
    await fetchJson("/api/child/stop", { method: "POST" });
    showToast("Forwarder остановлен");
    await loadData();
}

function renderChild(cfg, st) {
    document.getElementById("child-api-id").value = cfg.api_id || "";
    document.getElementById("child-api-hash").value = cfg.api_hash || "";
    document.getElementById("child-phone").value = cfg.phone || "";
    document.getElementById("child-history").value = cfg.history_limit || 0;
    document.getElementById("child-status").textContent = `Статус: ${st.running ? "работает" : "остановлен"}${st.code !== null ? " (code " + st.code + ")" : ""}`;
}

document.getElementById("child-save").addEventListener("click", saveChild);
document.getElementById("child-request").addEventListener("click", childRequestCode);
document.getElementById("child-confirm").addEventListener("click", childConfirmCode);
document.getElementById("child-start").addEventListener("click", childStart);
document.getElementById("child-stop").addEventListener("click", childStop);
