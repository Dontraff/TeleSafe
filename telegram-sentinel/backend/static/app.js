const STORAGE_KEY = "sentinel_api_base";
const DEFAULT_API_BASE = "https://sledlike-loris-sunnily.ngrok-free.dev";

function getApiBase() {
    // Проверяем query параметр (приоритет)
    const urlParam = new URLSearchParams(window.location.search).get("api");
    if (urlParam) {
        localStorage.setItem(STORAGE_KEY, urlParam);
        console.log("API_BASE из query параметра:", urlParam);
        return urlParam;
    }
    
    // Если открыто в Telegram WebApp
    if (window.Telegram?.WebApp) {
        // В Telegram WebApp используем ngrok URL, так как origin будет web.telegram.org
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved) {
            console.log("API_BASE из localStorage (Telegram WebApp):", saved);
            return saved;
        }
        console.log("API_BASE по умолчанию (Telegram WebApp):", DEFAULT_API_BASE);
        return DEFAULT_API_BASE;
    }
    
    // Проверяем сохраненное значение
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
        console.log("API_BASE из localStorage:", saved);
        return saved;
    }
    
    // Если задан глобально
    if (window.API_BASE) {
        console.log("API_BASE из window.API_BASE:", window.API_BASE);
        return window.API_BASE;
    }
    
    // Если открыто в браузере - используем текущий origin
    const currentOrigin = window.location.origin;
    
    // Проверяем, доступен ли API по текущему origin
    if (currentOrigin.includes('localhost') || 
        currentOrigin.includes('ngrok-free.dev') ||
        currentOrigin.includes('127.0.0.1')) {
        console.log("API_BASE из currentOrigin:", currentOrigin);
        return currentOrigin;
    }
    
    // Если ни одно условие не подошло, используем ngrok домен
    console.log("API_BASE по умолчанию:", DEFAULT_API_BASE);
    return DEFAULT_API_BASE;
}

const API_BASE = getApiBase();
console.log("Используется API_BASE:", API_BASE);
// WebSocket отключен - ngrok не поддерживает WebSocket в бесплатной версии
// const WS_URL = API_BASE.replace(/^http/, "ws") + "/ws/alerts";

let ws;

const state = {
    stats: null,
    contacts: [],
    threats: [],
    settings: null,
    childCfg: null,
    childStatus: null
};

// Инициализация после загрузки DOM
function initTabs() {
    const tabButtons = document.querySelectorAll(".tab-button");
    const tabPanels = document.querySelectorAll(".tab-panel");
    
    if (!tabButtons.length || !tabPanels.length) {
        console.warn("Табы не найдены, повторная попытка через 100ms");
        setTimeout(initTabs, 100);
        return;
    }
    
    tabButtons.forEach((btn) =>
        btn.addEventListener("click", () => {
            const target = btn.dataset.tab;
            tabButtons.forEach((b) => b.classList.remove("active"));
            tabPanels.forEach((p) => p.classList.remove("active"));
            btn.classList.add("active");
            const targetPanel = document.getElementById(target);
            if (targetPanel) {
                targetPanel.classList.add("active");
            }
            
            // Если открыли вкладку настроек, заполняем поля конфигурации
            if (target === "settings") {
                setTimeout(() => {
                    if (state.childCfg) {
                        renderChild(state.childCfg, state.childStatus);
                    } else {
                        // Если данных еще нет, загружаем их
                        fetchJson("/api/child/config").then(cfg => {
                            state.childCfg = cfg;
                            renderChild(cfg, state.childStatus || {});
                        }).catch(err => console.error("Ошибка загрузки конфигурации:", err));
                    }
                }, 50);
            }
        })
    );
}

function showToast(msg, type = "info") {
    const toast = document.getElementById("toast");
    if (!toast) {
        console.log("Toast:", msg);
        return;
    }
    toast.textContent = msg;
    toast.classList.remove("hidden");
    if (type === "error") {
        toast.style.backgroundColor = "#d32f2f";
    } else {
        toast.style.backgroundColor = "";
    }
    setTimeout(() => toast.classList.add("hidden"), 3000);
}

// Тестовые данные для fallback
function getFallbackStats() {
    return {
        "messages_today": 42,
        "active_contacts": 5,
        "threats_today": 2,
        "threats_last_hour": 0,
        "blocked_count": 1,
        "risk_level": "medium",
        "hours": Array.from({length: 24}, (_, i) => i),
        "hourly_activity": Array(24).fill(0).map(() => Math.floor(Math.random() * 30)),
        "top_contacts": [
            {
                "name": "Тестовый контакт",
                "phone": "+7 900 123-45-67",
                "country": "Россия",
                "status": "safe",
                "threat_score": 10
            }
        ],
        "screen_time_minutes": 120
    };
}

function getFallbackContacts() {
    return [];
}

// Кэш для быстрой загрузки
const CACHE_KEY = 'sentinel_cache';
const CACHE_TTL = 30000; // 30 секунд

function getCached(key) {
    try {
        const cached = localStorage.getItem(CACHE_KEY + '_' + key);
        if (!cached) return null;
        const data = JSON.parse(cached);
        if (Date.now() - data.timestamp > CACHE_TTL) {
            localStorage.removeItem(CACHE_KEY + '_' + key);
            return null;
        }
        return data.value;
    } catch {
        return null;
    }
}

function setCached(key, value) {
    try {
        localStorage.setItem(CACHE_KEY + '_' + key, JSON.stringify({
            value,
            timestamp: Date.now()
        }));
    } catch {}
}

function clearCache() {
    try {
        const keys = Object.keys(localStorage);
        keys.forEach(key => {
            if (key.startsWith(CACHE_KEY)) {
                localStorage.removeItem(key);
            }
        });
    } catch {}
}

async function fetchJson(path, options = {}) {
    const url = API_BASE + path;
    const cacheKey = path.replace(/\//g, '_');
    
    console.log(`[fetchJson] Запрос: ${url}`);
    
    // Проверяем кэш для GET запросов
    if (!options.method || options.method === 'GET') {
        const cached = getCached(cacheKey);
        if (cached !== null) {
            console.log(`[fetchJson] Используем кэш для ${path}`);
            // Загружаем из кэша, но обновляем в фоне
            setTimeout(() => fetchJson(path, { ...options, skipCache: true }), 100);
            return cached;
        }
    }
    
    // Таймаут 8 секунд для мобильных (увеличено)
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 8000);
    
    try {
        const response = await fetch(url, {
            mode: 'cors',
            credentials: 'omit',
            signal: controller.signal,
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'ngrok-skip-browser-warning': 'true',
                ...options.headers
            },
            ...options
        });
        
        console.log(`[fetchJson] Ответ: ${response.status} ${response.statusText} для ${path}`);
        
        clearTimeout(timeoutId);
        
        // Проверяем что ответ не пустой и это JSON
        const contentType = response.headers.get('content-type') || '';
        const text = await response.text();
        
        if (!response.ok) {
            // Пробуем распарсить ошибку как JSON
            if (text && contentType.includes('application/json')) {
                try {
                    const errorData = JSON.parse(text);
                    return errorData;
                } catch (e) {
                    // Не удалось распарсить, продолжаем
                }
            }
            // Если не JSON, создаем объект ошибки
            return {
                ok: false,
                error: `HTTP ${response.status}: ${response.statusText}`,
                message: text || `Ошибка ${response.status}`
            };
        }
        
        // Проверяем, не вернул ли ngrok HTML страницу (warning page)
        if (contentType.includes('text/html') || (text && text.includes('ngrok'))) {
            console.warn(`Ngrok вернул HTML вместо JSON для ${url}. Возможно, нужно нажать "Visit Site" на странице ngrok.`);
            // Возвращаем fallback данные для основных эндпоинтов
            if (url.includes('/api/stats')) {
                return getFallbackStats();
            }
            if (url.includes('/api/contacts')) {
                return [];
            }
            if (url.includes('/api/threats')) {
                return [];
            }
            if (url.includes('/api/settings')) {
                return { sensitivity: 50 };
            }
            if (url.includes('/api/child/config')) {
                return { api_id: null, api_hash: null, phone: null, history_limit: 0 };
            }
            if (url.includes('/api/child/status')) {
                return { running: false };
            }
            // Для остальных возвращаем ошибку
            throw new Error('Ngrok вернул HTML страницу. Откройте ngrok URL в браузере и нажмите "Visit Site".');
        }
        
        if (!contentType.includes('application/json')) {
            if (!text || text.trim() === '') {
                return null;
            }
            try {
                return JSON.parse(text);
            } catch {
                throw new Error(`Ожидался JSON, получен: ${contentType}`);
            }
        }
        
        if (!text || text.trim() === '') {
            return null;
        }
        
        const data = JSON.parse(text);
        
        // Кэшируем успешные ответы
        if (!options.skipCache && (!options.method || options.method === 'GET')) {
            setCached(cacheKey, data);
        }
        
        return data;
    } catch (error) {
        clearTimeout(timeoutId);
        
        // Если таймаут - пробуем кэш
        if (error.name === 'AbortError') {
            const cached = getCached(cacheKey);
            if (cached !== null) {
                console.warn(`Таймаут для ${path}, используем кэш`);
                return cached;
            }
        }
        
        console.error(`Fetch error for ${url}:`, error);
        
        // Fallback данные
        if (path === '/api/stats') {
            return getFallbackStats();
        }
        if (path === '/api/contacts') {
            return getFallbackContacts();
        }
        if (path === '/api/threats') {
            return [];
        }
        if (path === '/api/settings') {
            return { sensitivity: 50, monitoring_enabled: true, whitelist: [] };
        }
        if (path === '/api/child/config') {
            return { api_id: null, api_hash: null, phone: null, history_limit: 0 };
        }
        if (path === '/api/child/status') {
            return { running: false };
        }
        
        throw error;
    }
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
    if (!stats) return;
    const titles = {
        low: "Всё спокойно",
        medium: "Нужен контроль",
        high: "Высокий риск",
    };
    const riskTitle = document.getElementById("risk-title");
    const riskSubtitle = document.getElementById("risk-subtitle");
    const heroThreats = document.getElementById("hero-threats-hour");
    const heroScreen = document.getElementById("hero-screen-time");
    
    if (riskTitle) riskTitle.textContent = titles[stats.risk_level] || "—";
    if (riskSubtitle) riskSubtitle.textContent = `Текущий уровень: ${riskBadge(stats.risk_level)}`;
    if (heroThreats) heroThreats.textContent = stats.threats_last_hour ?? "–";
    if (heroScreen) heroScreen.textContent = stats.screen_time_minutes ?? "–";
    
    // Отображаем информацию об аккаунте ребенка, если есть
    if (state.childCfg && state.childCfg.phone) {
        const heroCard = document.querySelector(".hero");
        if (heroCard) {
            let accountInfo = heroCard.querySelector(".account-info");
            if (!accountInfo) {
                accountInfo = document.createElement("div");
                accountInfo.className = "account-info";
                accountInfo.style.cssText = "margin-top: 10px; padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.1); font-size: 0.9em;";
                heroCard.querySelector("div:first-child").appendChild(accountInfo);
            }
            const status = state.childStatus?.running ? "✅ Активен" : "⏸️ Остановлен";
            accountInfo.innerHTML = `<p class="muted" style="margin: 0;">Аккаунт: ${state.childCfg.phone} • ${status}</p>`;
        }
    }
}

function renderStats(stats) {
    if (!stats) return;
    const statsCards = document.getElementById("stats-cards");
    if (!statsCards) return;
    statsCards.innerHTML = `
        <div class="stat-card"><p>Сообщений сегодня</p><strong>${stats.messages_today}</strong></div>
        <div class="stat-card"><p>Активных контактов</p><strong>${stats.active_contacts}</strong></div>
        <div class="stat-card"><p>Угроз сегодня</p><strong>${stats.threats_today}</strong></div>
        <div class="stat-card"><p>Угроз за час</p><strong>${stats.threats_last_hour}</strong></div>
        <div class="stat-card"><p>Блокировок</p><strong>${stats.blocked_count}</strong></div>
        <div class="stat-card"><p>Экран, мин</p><strong>${stats.screen_time_minutes}</strong></div>
    `;

    const chart = document.getElementById("activity-chart");
    if (chart && stats.hourly_activity) {
        chart.innerHTML = "";
        const maxVal = Math.max(...stats.hourly_activity);
        if (stats.hours) {
            stats.hours.forEach((hour, idx) => {
                const height = maxVal ? Math.round((stats.hourly_activity[idx] / maxVal) * 100) : 0;
                const bar = document.createElement("div");
                bar.className = "bar";
                bar.style.height = `${height}%`;
                bar.title = `${hour}:00 — ${stats.hourly_activity[idx]} сообщений`;
                chart.appendChild(bar);
            });
        }
    }

    const topWrap = document.getElementById("top-contacts");
    if (topWrap) {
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
}

function renderContacts(contacts) {
    if (!contacts) return;
    const container = document.getElementById("contacts-list");
    if (!container) return;
    container.innerHTML = "";
    contacts.forEach((c) => {
        const div = document.createElement("div");
        div.className = `contact ${statusClass(c.status)}`;
        const signals = (c.signals || []).map((s) => `<span class="chip">${s}</span>`).join(" ");
        div.innerHTML = `
            <div>
                <strong>${c.name}</strong>
                <p>${c.phone || "номер не указан"} • ${c.country || "страна неизвестна"}</p>
                <p class="muted">Сообщений сегодня: ${c.messages_today ?? 0}</p>
                <div class="signals">${signals || "<span class='muted'>Сигналов нет</span>"}</div>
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
            clearCache(); // Очищаем кэш после блокировки
            showToast("Контакт заблокирован");
            await loadData();
        })
    );
}

function renderThreats(threats) {
    if (!threats) return;
    const list = document.getElementById("threats-list");
    if (!list) return;
    if (!threats.length) {
        list.innerHTML = "<p>Угрозы не обнаружены.</p>";
        return;
    }
    list.innerHTML = threats
        .map(
            (t) => `
            <div class="threat">
                <div>
                    <strong>${t.contact_name || 'Неизвестный'}</strong>
                    <p>${t.reason || 'Причина не указана'}</p>
                </div>
                <small>${t.created_at || ''}</small>
            </div>
        `
        )
        .join("");
}

function renderSettings(settings, aiStatus) {
    if (!settings) return;
    const monitoringToggle = document.getElementById("monitoring-toggle");
    const sensitivity = document.getElementById("sensitivity");
    const whitelist = document.getElementById("whitelist");
    
    if (monitoringToggle) monitoringToggle.checked = settings.monitoring_enabled;
    if (sensitivity) sensitivity.value = settings.sensitivity;
    if (whitelist) whitelist.value = (settings.whitelist || []).join(",");
    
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
    clearCache(); // Очищаем кэш после изменения настроек
    showToast("Настройки сохранены");
    await loadData(); // Обновляем данные
}

// Показываем индикатор загрузки
function showLoader(show) {
    let loader = document.getElementById('page-loader');
    if (show && !loader) {
        loader = document.createElement('div');
        loader.id = 'page-loader';
        loader.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(5, 6, 10, 0.95);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
            flex-direction: column;
        `;
        loader.innerHTML = `
            <div style="width: 40px; height: 40px; border: 3px solid rgba(79, 155, 255, 0.3); border-top-color: #4f9bff; border-radius: 50%; animation: spin 0.8s linear infinite;"></div>
            <p style="color: white; margin-top: 15px; font-size: 14px;">Загрузка...</p>
        `;
        document.body.appendChild(loader);
        
        // Добавляем анимацию
        if (!document.getElementById('loader-style')) {
            const style = document.createElement('style');
            style.id = 'loader-style';
            style.textContent = '@keyframes spin { to { transform: rotate(360deg); } }';
            document.head.appendChild(style);
        }
    }
    if (loader) {
        loader.style.display = show ? 'flex' : 'none';
    }
}

async function loadData() {
    showLoader(true);
    
    try {
        // Этап 1: Загружаем критичные данные (статистика) - показываем сразу
        const stats = await fetchJson("/api/stats").catch(() => getFallbackStats());
        state.stats = stats;
        renderHero(stats);
        renderStats(stats);
        showLoader(false); // Скрываем загрузчик после первого этапа
        
        // Этап 2: Загружаем остальные данные параллельно
        const [contacts, threats, settings, childCfg, childSt, aiStatus] = await Promise.all([
            fetchJson("/api/contacts").catch(() => []),
            fetchJson("/api/threats").catch(() => []),
            fetchJson("/api/settings").catch(() => ({ sensitivity: 50, monitoring_enabled: true, whitelist: [] })),
            fetchJson("/api/child/config").catch(() => ({ api_id: null, api_hash: null, phone: null, history_limit: 0 })),
            fetchJson("/api/child/status").catch(() => ({ running: false })),
            fetchJson("/api/ai/status").catch(() => ({ available: false, message: "Не удалось проверить статус" })),
        ]);
        
        state.contacts = contacts;
        state.threats = threats;
        state.settings = settings;
        state.childCfg = childCfg;
        state.childStatus = childSt;
        state.aiStatus = aiStatus;

        // Обновляем остальные секции
        renderContacts(contacts);
        renderThreats(threats);
        renderSettings(settings, aiStatus);
        renderChild(childCfg, childSt);
        
    } catch (error) {
        console.error("Ошибка загрузки данных:", error);
        showLoader(false);
        showToast("Ошибка загрузки данных", "error");
    }
}

// Инициализация Telegram WebApp
function initTelegramWebApp() {
    if (window.Telegram?.WebApp) {
        const tg = window.Telegram.WebApp;
        tg.ready();
        tg.expand(); // Разворачиваем на весь экран
        
        // Настраиваем цветовую схему
        tg.setHeaderColor('#05060a');
        tg.setBackgroundColor('#05060a');
        
        console.log("Telegram WebApp инициализирован");
        console.log("Версия:", tg.version);
        console.log("Платформа:", tg.platform);
    } else {
        console.log("Не запущено в Telegram WebApp");
    }
}

// Инициализация после загрузки DOM
function initApp() {
    try {
        // Инициализируем Telegram WebApp
        initTelegramWebApp();
        
        // Инициализируем табы
        initTabs();
        
        // Инициализируем кнопки
        const saveSettingsBtn = document.getElementById("save-settings");
        const refreshBtn = document.getElementById("refresh-btn");
        
        if (saveSettingsBtn) {
            saveSettingsBtn.addEventListener("click", saveSettings);
        }
        if (refreshBtn) {
            refreshBtn.addEventListener("click", loadData);
        }
        
        // Загружаем данные
        loadData().catch((err) => console.error("Ошибка загрузки данных:", err));
    } catch (error) {
        console.error("Ошибка инициализации приложения:", error);
        // Показываем сообщение об ошибке
        const errorDiv = document.createElement('div');
        errorDiv.style.cssText = 'padding: 20px; text-align: center; color: white;';
        errorDiv.innerHTML = `
            <h2>Ошибка загрузки</h2>
            <p>${error.message}</p>
            <button onclick="location.reload()" style="margin-top: 20px; padding: 10px 20px; background: #4f9bff; color: white; border: none; border-radius: 5px; cursor: pointer;">
                Перезагрузить
            </button>
        `;
        document.body.appendChild(errorDiv);
    }
}

// Ждем загрузки DOM
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initApp);
} else {
    // DOM уже загружен
    initApp();
}

// --- Child / forwarder controls --------------------------------------------
async function saveChild() {
    const apiIdEl = document.getElementById("child-api-id");
    const apiHashEl = document.getElementById("child-api-hash");
    const phoneEl = document.getElementById("child-phone");
    const historyEl = document.getElementById("child-history");
    
    const apiIdValue = apiIdEl ? apiIdEl.value.trim() : "";
    const apiHashValue = apiHashEl ? apiHashEl.value.trim() : "";
    const phoneValue = phoneEl ? phoneEl.value.trim() : "";
    const historyValue = historyEl ? historyEl.value.trim() : "";
    
    console.log("Сохранение конфигурации - исходные значения:", {
        apiIdValue,
        apiHashValue,
        phoneValue,
        historyValue
    });
    
    // Проверяем обязательные поля
    if (!apiIdValue) {
        showToast("Ошибка: API ID не может быть пустым");
        return;
    }
    
    if (!apiHashValue) {
        showToast("Ошибка: API Hash не может быть пустым");
        return;
    }
    
    if (!phoneValue) {
        showToast("Ошибка: Номер телефона не может быть пустым");
        return;
    }
    
    // Проверяем что API ID - число
    const apiIdNum = parseInt(apiIdValue);
    if (isNaN(apiIdNum)) {
        showToast("Ошибка: API ID должен быть числом");
        return;
    }
    
    // Формируем тело запроса
    const body = {
        api_id: apiIdNum,
        api_hash: apiHashValue,
        phone: phoneValue,
        history_limit: historyValue ? parseInt(historyValue) : 0
    };
    
    console.log("Отправляем данные:", body);
    
    try {
        const result = await fetchJson("/api/child/config", { 
            method: "POST", 
            body: JSON.stringify(body) 
        });
        
        console.log("Результат сохранения:", result);
        
        if (result.ok) {
            clearCache(); // Очищаем кэш после изменения конфигурации
            showToast("Конфигурация сохранена успешно");
            // Обновляем state
            if (result.config) {
                state.childCfg = result.config;
                console.log("Обновлен state.childCfg:", result.config);
            }
            // Перезагружаем данные
            await loadData();
        } else {
            showToast("Ошибка сохранения: " + (result.message || result.error || "неизвестная ошибка"));
        }
    } catch (error) {
        console.error("Ошибка при сохранении:", error);
        showToast("Ошибка: " + error.message);
    }
}

async function childRequestCode() {
    try {
        const result = await fetchJson("/api/child/request_code", { method: "POST" });
        if (result.ok) {
            showToast("Код запрошен, ждите SMS");
        } else {
            showToast(result.message || result.error || "Ошибка запроса кода");
        }
    } catch (error) {
        showToast("Ошибка: " + error.message);
    }
}

async function childConfirmCode() {
    const code = document.getElementById("child-code").value;
    if (!code) return showToast("Введите код");
    try {
        const result = await fetchJson("/api/child/confirm_code", { method: "POST", body: JSON.stringify({ code }) });
        if (result.ok) {
            showToast("Код подтверждён, forwarder запущен");
            await loadData();
        } else {
            showToast(result.message || result.error || "Ошибка подтверждения кода");
        }
    } catch (error) {
        showToast("Ошибка: " + error.message);
    }
}

async function childStart() {
    try {
        const result = await fetchJson("/api/child/start", { method: "POST" });
        if (result.ok) {
            showToast("Forwarder запущен");
            await loadData();
        } else {
            showToast(result.message || result.error || "Ошибка запуска forwarder");
        }
    } catch (error) {
        showToast("Ошибка: " + error.message);
    }
}

async function childStop() {
    await fetchJson("/api/child/stop", { method: "POST" });
    showToast("Forwarder остановлен");
    await loadData();
}

function renderChild(cfg, st) {
    if (!cfg) {
        console.warn("renderChild: cfg is null/undefined");
        return;
    }
    
    console.log("renderChild вызвана с данными:", {
        api_id: cfg.api_id,
        api_hash: cfg.api_hash ? "***" : null,
        phone: cfg.phone ? "***" : null,
        history_limit: cfg.history_limit
    });
    
    // Функция для безопасного установления значения
    function setValue(elementId, value) {
        const el = document.getElementById(elementId);
        if (el) {
            // Для пустых значений устанавливаем пустую строку
            el.value = value !== null && value !== undefined ? value : "";
            return true;
        } else {
            console.warn(`Элемент ${elementId} не найден в DOM`);
            return false;
        }
    }
    
    // Устанавливаем значения
    setValue("child-api-id", cfg.api_id);
    setValue("child-api-hash", cfg.api_hash);
    setValue("child-phone", cfg.phone);
    setValue("child-history", cfg.history_limit || 0);
    
    // Обновляем статус forwarder если есть
    const statusEl = document.getElementById("child-status");
    if (statusEl && st) {
        statusEl.textContent = st.running ? "✅ Запущен" : "⏸️ Остановлен";
        if (st.message) {
            statusEl.title = st.message;
        }
    }
}

// Инициализация при загрузке
function initChildControls() {
    const saveBtn = document.getElementById("child-save");
    const requestBtn = document.getElementById("child-request");
    const confirmBtn = document.getElementById("child-confirm");
    const startBtn = document.getElementById("child-start");
    const stopBtn = document.getElementById("child-stop");
    
    if (saveBtn) saveBtn.addEventListener("click", saveChild);
    if (requestBtn) requestBtn.addEventListener("click", childRequestCode);
    if (confirmBtn) confirmBtn.addEventListener("click", childConfirmCode);
    if (startBtn) startBtn.addEventListener("click", childStart);
    if (stopBtn) stopBtn.addEventListener("click", childStop);
}

// Инициализация при загрузке DOM
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initChildControls);
} else {
    initChildControls();
}