package com.telesafe.guard

/**
 * Глобальная конфигурация TeleSafe для MVP.
 *
 * safeMode = true  -> анализ только по уведомлениям (NotificationListener), без чтения экрана.
 * safeMode = false -> полный режим: Accessibility + уведомления.
 *
 * Для простоты это in-memory флаг; позже можно вынести в DataStore.
 */
object TeleSafeConfig {
    @Volatile
    var safeMode: Boolean = true
}

