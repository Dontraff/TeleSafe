це разгон
газ в пол
Double D 
# 📱 Telesafe - Полное описание функционала

## 🎯 Обзор проекта

**Telesafe** — это комплексная система родительского контроля для Android, которая защищает детей в цифровом и реальном мире. Система включает:

1. **Мониторинг Telegram** с AI-анализом сообщений и файлов
2. **Родительский контроль** с GPS-трекингом, ограничением времени и блокировкой приложений
3. **Автоматическое обнаружение угроз** через OpenAI GPT
4. **Система уведомлений** для родителей

---

## 🔧 Бэкенд (Backend)

### Технологии
- **FastAPI** — веб-фреймворк
- **SQLite** — база данных
- **Telethon** — работа с Telegram API
- **OpenAI GPT** — AI-анализ сообщений и файлов
- **Python 3.8+**

### Основные API Endpoints

#### 1. Telegram мониторинг

##### `POST /api/ingest`
Получение и анализ сообщений из Telegram.

**Что делает:**
- Получает сообщения от forwarder
- Анализирует текст через AI (`analyze_message`)
- Анализирует файлы через AI (`analyze_file`)
- Определяет уровень угрозы (0-100)
- Автоматически создает уведомления для родителей при обнаружении угроз

**Типы угроз:**
- `telegram_fraud` — финансовое мошенничество (critical)
- `telegram_bullying` — буллинг и агрессия (high)
- `telegram_grooming` — опасный контакт (critical)
- `dangerous_file` — опасный файл (critical)
- `suspicious_telegram` — подозрительное сообщение (high)

##### `GET /api/stats`
Получить статистику мониторинга.

**Возвращает:**
- Количество сообщений за сегодня
- Активные контакты
- Угрозы за сегодня/час
- Заблокированные контакты
- Уровень риска (low/medium/high)
- График активности по часам

##### `GET /api/contacts`
Получить список контактов с оценкой угрозы.

##### `GET /api/threats`
Получить список всех обнаруженных угроз.

##### `POST /api/block/{contact_id}`
Заблокировать контакт.

#### 2. Настройки Telegram

##### `GET /api/child/config`
Получить конфигурацию Telegram (api_id, api_hash, phone, session_string).

##### `POST /api/child/config`
Сохранить конфигурацию Telegram.

##### `POST /api/child/auto_register`
Автоматическая регистрация Telegram приложения на my.telegram.org.

**Что делает:**
- Автоматически регистрирует приложение
- Получает api_id и api_hash
- Возвращает credentials для использования

##### `POST /api/child/start`
Запустить мониторинг Telegram.

##### `POST /api/child/stop`
Остановить мониторинг Telegram.

##### `GET /api/child/status`
Получить статус мониторинга.

#### 3. Родительский контроль

##### `GET /api/parent-control/settings`
Получить настройки родительского контроля для устройства ребенка.

**Возвращает:**
- Возрастной профиль (preschooler, elementary, middle, teenager)
- Суточный лимит времени (минуты)
- Время сна (bedtime_start, bedtime_end)
- Включенные функции (web_filter, app_blocking, location_tracking, telegram_monitoring)
- Список заблокированных приложений
- Лимиты времени по приложениям

##### `POST /api/parent-control/settings`
Обновить настройки родительского контроля.

##### `POST /api/parent-control/location`
Отправить текущее местоположение устройства ребенка.

**Параметры:**
- `child_device_id` — ID устройства
- `latitude`, `longitude` — координаты
- `accuracy` — точность GPS
- `timestamp` — время получения

##### `GET /api/parent-control/location/history`
Получить историю местоположений.

**Параметры:**
- `child_device_id` — ID устройства
- `start_date`, `end_date` — диапазон дат (опционально)

##### `POST /api/parent-control/app-usage`
Отправить отчет об использовании приложений.

**Параметры:**
- `child_device_id` — ID устройства
- `date` — дата отчета
- `usage` — массив с данными по приложениям (package_name, app_name, usage_time)

##### `GET /api/parent-control/app-usage/report`
Получить отчет об использовании приложений.

**Параметры:**
- `child_device_id` — ID устройства
- `start_date`, `end_date` — диапазон дат

##### `POST /api/parent-control/alerts`
Создать уведомление для родителя.

**Параметры:**
- `child_device_id` — ID устройства
- `alert_type` — тип уведомления
- `message` — текст сообщения
- `severity` — уровень (low, medium, high, critical)
- `metadata` — дополнительные данные (JSON)

##### `GET /api/parent-control/alerts`
Получить список уведомлений.

**Параметры:**
- `child_device_id` — ID устройства
- `unread_only` — только непрочитанные (опционально)

##### `PUT /api/parent-control/alerts/{alert_id}/read`
Отметить уведомление как прочитанное.

##### `POST /api/parent-control/time-request`
Создать запрос ребенка на дополнительное время.

**Параметры:**
- `child_device_id` — ID устройства
- `requested_minutes` — запрашиваемые минуты
- `reason` — причина запроса

##### `GET /api/parent-control/time-requests`
Получить список запросов на время.

**Параметры:**
- `child_device_id` — ID устройства
- `status` — статус (pending, approved, rejected) — опционально

##### `PUT /api/parent-control/time-request/{request_id}/approve`
Одобрить запрос на время.

##### `PUT /api/parent-control/time-request/{request_id}/reject`
Отклонить запрос на время.

##### `GET /api/parent-control/blocked-apps`
Получить список заблокированных приложений.

**Параметры:**
- `child_device_id` — ID устройства

##### `POST /api/parent-control/blocked-apps`
Заблокировать приложение.

**Параметры:**
- `child_device_id` — ID устройства
- `package_name` — имя пакета приложения

##### `DELETE /api/parent-control/blocked-apps`
Разблокировать приложение.

**Параметры:**
- `child_device_id` — ID устройства
- `package_name` — имя пакета приложения

##### `POST /api/parent-control/add-time`
Добавить время ребенку.

**Параметры:**
- `child_device_id` — ID устройства
- `minutes` — количество минут

##### `POST /api/parent-control/device-lock`
Заблокировать устройство ребенка.

**Параметры:**
- `child_device_id` — ID устройства
- `reason` — причина блокировки (опционально)

##### `POST /api/parent-control/device-unlock`
Разблокировать устройство ребенка.

**Параметры:**
- `child_device_id` — ID устройства

##### `GET /api/parent-control/device-commands`
Получить команды для устройства (lock/unlock).

**Параметры:**
- `child_device_id` — ID устройства

##### `GET /api/parent-control/statistics`
Получить статистику по устройству ребенка.

**Возвращает:**
- Время онлайн (минуты)
- Уровень батареи (%)
- Количество угроз за сегодня
- Последнее местоположение
- Использование приложений за сегодня

#### 4. Настройки системы

##### `GET /api/settings`
Получить настройки мониторинга.

##### `POST /api/settings`
Обновить настройки мониторинга.

**Параметры:**
- `monitoring_enabled` — включен ли мониторинг
- `sensitivity` — чувствительность (0-100)
- `whitelist` — список разрешенных контактов

##### `GET /api/ai/status`
Проверить статус AI-анализа.

**Возвращает:**
- Доступность библиотеки OpenAI
- Настроен ли API ключ
- Готовность к работе

### База данных

#### Таблицы

**settings** — настройки мониторинга
- `id`, `monitoring_enabled`, `sensitivity`, `whitelist`

**child_config** — конфигурация Telegram
- `id`, `api_id`, `api_hash`, `phone`, `history_limit`, `session_string`

**contacts** — контакты Telegram
- `id`, `tg_id`, `name`, `status`, `threat_score`, `last_message_text`, `last_file`, `reason`

**messages** — сообщения
- `id`, `contact_id`, `text`, `file_name`, `sent_at`

**threats** — обнаруженные угрозы
- `id`, `contact_id`, `reason`, `created_at`

**parent_control_settings** — настройки родительского контроля
- `id`, `child_device_id`, `parent_device_id`, `age_profile`, `daily_time_limit`, `bedtime_start`, `bedtime_end`, `web_filter_enabled`, `app_blocking_enabled`, `location_tracking_enabled`, `telegram_monitoring_enabled`, `sleep_time_enabled`, `created_at`, `updated_at`

**location_history** — история местоположений
- `id`, `child_device_id`, `latitude`, `longitude`, `accuracy`, `timestamp`, `address`

**app_usage_reports** — отчеты об использовании приложений
- `id`, `child_device_id`, `package_name`, `app_name`, `usage_time`, `date`

**alerts** — уведомления
- `id`, `child_device_id`, `alert_type`, `message`, `severity`, `timestamp`, `read`, `metadata`

**time_requests** — запросы на время
- `id`, `child_device_id`, `requested_minutes`, `reason`, `status`, `granted_minutes`, `parent_response`, `created_at`, `responded_at`

**blocked_apps** — заблокированные приложения
- `id`, `child_device_id`, `package_name`, `blocked_at`

**device_commands** — команды для устройства
- `id`, `child_device_id`, `command_type`, `command_data`, `status`, `created_at`, `executed_at`

### AI-анализ

#### Анализ сообщений (`analyze_message`)

**Обнаруживаемые угрозы:**
- **Финансовое мошенничество** (fraud) — просьбы перевести деньги, криптовалютные схемы
- **Агрессивное общение** (aggression) — оскорбления, угрозы, нецензурная лексика
- **Буллинг** (bullying) — травля, унижения, кибербуллинг
- **Груминг** (grooming) — попытки выманить фото, личные данные, подозрительные встречи
- **Нецензурный контент** (inappropriate) — взрослый контент, неподходящий материал

**Возвращает:**
- `score` — оценка угрозы (0-100)
- `threat_type` — тип угрозы
- `explanation` — объяснение
- `severity` — уровень серьезности (low, medium, high, critical)

#### Анализ файлов (`analyze_file`)

**Автоматическая блокировка:**
- Опасные расширения: `.apk`, `.exe`, `.bat`, `.cmd`, `.scr`, `.vbs`, `.js`, `.jar`, `.dll`, `.msi`
- Score: **95** (критическая угроза)

**AI-анализ подозрительных файлов:**
- Архивы: `.zip`, `.rar`, `.7z`
- Документы: `.pdf`, `.doc`, `.docx`, `.xls`, `.xlsx`
- Большие файлы (>10MB)

**Типы угроз файлов:**
- `malware` — вирусы/трояны/стиллеры
- `phishing` — фишинг документы
- `inappropriate` — взрослый контент
- `suspicious` — подозрительные файлы

**Возвращает:**
- `score` — оценка угрозы (0-100)
- `explanation` — объяснение
- `source` — источник анализа

---

## 📱 Android приложение (Frontend)

### Технологии
- **Kotlin** — основной язык
- **Jetpack Compose** — UI (предпочтительно)
- **Room Database** — локальная БД
- **Retrofit** — HTTP клиент
- **Coroutines & Flow** — асинхронность
- **Google Play Services** — Location & Maps
- **Foreground Services** — фоновые сервисы
- **MVVM** — архитектурный паттерн

### Архитектура

```
android-app/app/src/main/java/com/telesafe/sentinel/
├── MainActivity.kt                    # Главный экран
├── service/
│   ├── TelegramSessionFinder.kt      # Поиск сессии Telegram
│   ├── ApiService.kt                 # API клиент
│   ├── LocationService.kt             # Получение геолокации
│   └── TelegramMonitorService.kt      # Мониторинг Telegram
└── parentcontrol/
    ├── domain/model/                 # Модели данных
    │   ├── Location.kt
    │   ├── AppUsage.kt
    │   ├── TimeLimit.kt
    │   ├── BlockedApp.kt
    │   ├── AgeProfile.kt
    │   ├── ParentControlSettings.kt
    │   └── Alert.kt
    ├── data/
    │   ├── local/                    # Room Database
    │   │   ├── entities/
    │   │   │   ├── LocationEntity.kt
    │   │   │   └── AppUsageEntity.kt
    │   │   ├── dao/
    │   │   │   ├── LocationDao.kt
    │   │   │   └── AppUsageDao.kt
    │   │   ├── database/
    │   │   │   └── ParentControlDatabase.kt
    │   │   └── repository/
    │   │       └── LocalDataRepository.kt
    │   ├── remote/                   # API
    │   │   ├── api/
    │   │   │   └── ParentControlApi.kt
    │   │   └── dto/
    │   │       ├── ParentControlSettingsDto.kt
    │   │       ├── LocationDto.kt
    │   │       ├── AppUsageDto.kt
    │   │       ├── AlertDto.kt
    │   │       └── TimeRequestDto.kt
    │   └── repository/
    │       └── ParentControlRepository.kt
    ├── service/                      # Фоновые сервисы
    │   ├── LocationTrackingService.kt
    │   ├── AppUsageTrackerService.kt
    │   ├── TimeLimitEnforcerService.kt
    │   ├── GeofenceManager.kt
    │   ├── ParentControlService.kt
    │   ├── DataSyncWorker.kt
    │   └── NotificationService.kt
    └── ParentDashboardActivity.kt    # Dashboard родителя
```

### Основные компоненты

#### 1. MainActivity
Главный экран приложения.

**Функции:**
- Поиск сессии Telegram на устройстве
- Автоматическая регистрация Telegram приложения
- Запуск/остановка мониторинга
- Отображение статуса и информации о сессии

#### 2. TelegramSessionFinder
Поиск и извлечение файла сессии Telegram на Android.

**Пути поиска:**
- `/data/data/org.telegram.messenger/files/sessions/`
- `/data/data/org.telegram.messenger.web/files/sessions/`
- `/sdcard/Telegram/`

**Использует:**
- Официальные Android API credentials (API ID: 4, API Hash: 014b35b6184100b085b0d0572f9b5103)

#### 3. ApiService
HTTP клиент для взаимодействия с бекендом.

**Методы:**
- `saveChildConfig()` — сохранить конфигурацию
- `startMonitoring()` — запустить мониторинг
- `stopMonitoring()` — остановить мониторинг
- `getStatus()` — получить статус
- `getParentControlSettings()` — получить настройки
- `updateParentControlSettings()` — обновить настройки
- `sendLocation()` — отправить местоположение
- `getLocationHistory()` — получить историю
- `sendAppUsage()` — отправить отчет об использовании
- `createAlert()` — создать уведомление
- `getAlerts()` — получить уведомления
- `markAlertAsRead()` — отметить прочитанным
- `requestTime()` — запросить время
- `getBlockedApps()` — получить заблокированные приложения
- `addBlockedApp()` — заблокировать приложение
- `removeBlockedApp()` — разблокировать приложение
- `addTimeToChild()` — добавить время
- `lockDevice()` — заблокировать устройство
- `unlockDevice()` — разблокировать устройство
- `getStatistics()` — получить статистику
- `approveTimeRequest()` — одобрить запрос
- `rejectTimeRequest()` — отклонить запрос
- `getTimeRequests()` — получить запросы
- `getDeviceCommands()` — получить команды

#### 4. LocationTrackingService
Фоновый сервис отслеживания местоположения.

**Функции:**
- GPS-трекинг в реальном времени
- Сохранение в локальную БД (Room)
- Автоматическая синхронизация с бекендом
- Обновление каждые 5 минут
- История местоположений

#### 5. AppUsageTrackerService
Мониторинг использования приложений.

**Функции:**
- Отслеживание времени использования по приложениям
- Отслеживание общего времени использования
- Генерация отчетов
- Сохранение в локальную БД

#### 6. TimeLimitEnforcerService
Принудительное ограничение времени использования.

**Функции:**
- Блокировка экрана при превышении лимита
- Применение расписания (время сна)
- Уведомления о времени
- Индивидуальные лимиты для приложений

#### 7. TelegramMonitorService
Мониторинг новых угроз в Telegram.

**Функции:**
- Проверка новых уведомлений каждые 10 секунд
- Автоматические push-уведомления при обнаружении угроз
- Открытие деталей при клике на уведомление

#### 8. NotificationService
Сервис для показа уведомлений в Android.

**Функции:**
- Показ уведомлений о угрозах
- Разные типы уведомлений (fraud, bullying, grooming, dangerous_file)
- Разные уровни серьезности (low, medium, high, critical)
- Открытие деталей при клике

#### 9. ParentDashboardActivity
Dashboard для родителя.

**Функции:**
- Отображение текущего местоположения на карте
- Статистика использования времени
- Последние уведомления
- Быстрые действия (добавить время, заблокировать устройство, позвонить)
- Загрузка статистики из бекенда

### Разрешения

**Необходимые разрешения:**
- `READ_EXTERNAL_STORAGE` — чтение файлов сессии Telegram
- `INTERNET` — доступ к интернету
- `ACCESS_FINE_LOCATION` — точная геолокация
- `ACCESS_COARSE_LOCATION` — приблизительная геолокация
- `FOREGROUND_SERVICE` — фоновые сервисы
- `FOREGROUND_SERVICE_LOCATION` — GPS в фоне
- `WAKE_LOCK` — пробуждение устройства
- `MANAGE_EXTERNAL_STORAGE` — управление хранилищем (Android 11+)
- `PACKAGE_USAGE_STATS` — мониторинг использования приложений
- `BIND_ACCESSIBILITY_SERVICE` — блокировка приложений
- `SYSTEM_ALERT_WINDOW` — отображение поверх других приложений

### Минимальные требования
- **minSdk**: 24 (Android 7.0)
- **targetSdk**: 34 (Android 14)
- **compileSdk**: 34

---

## 🔄 Как работает система

### Поток обработки сообщения в Telegram:

```
1. Forwarder получает сообщение в Telegram
   ↓
2. Отправка в /api/ingest
   ↓
3. AI анализ текста → threat_type, score, severity
   ↓
4. AI анализ файла (если есть) → threat_type, score
   ↓
5. Итоговый score = max(правила, AI текст, AI файл)
   ↓
6. Если score >= threshold:
   - Создается alert в БД
   - Android получает уведомление
   - Родитель видит предупреждение
```

### Поток геолокации:

```
1. LocationTrackingService получает GPS координаты
   ↓
2. Сохранение в локальную БД (Room)
   ↓
3. DataSyncWorker синхронизирует с бекендом
   ↓
4. Родитель видит местоположение на карте
```

### Поток уведомлений:

```
1. Обнаружение угрозы в Telegram
   ↓
2. Создание alert в БД бекенда
   ↓
3. TelegramMonitorService проверяет новые alerts каждые 10 секунд
   ↓
4. NotificationService показывает push-уведомление
   ↓
5. Родитель видит уведомление и может открыть детали
```

---

## ⚙️ Настройка

### Бекенд

1. **Установка зависимостей:**
```bash
cd telegram-sentinel
pip install -r requirements.txt
```

2. **Настройка AI:**
Создайте файл `.env` в папке `telegram-sentinel/`:
```
OPENAI_API_KEY=sk-your-key-here
```

Получите ключ на: https://platform.openai.com/api-keys

3. **Запуск сервера:**
```bash
python main.py
```

Сервер запустится на `http://localhost:8020`

### Android

1. **Откройте проект в Android Studio**
2. **Настройте URL бекенда:**
В `MainActivity.kt` измените `getBackendUrl()`:
```kotlin
fun getBackendUrl(): String {
    return "http://YOUR_SERVER_IP:8020"
}
```

3. **Соберите APK:**
```bash
cd android-app
gradlew.bat assembleDebug
```

APK будет в: `app/build/outputs/apk/debug/app-debug.apk`

---

## ✅ Реализованные функции

### Бекенд
- ✅ Автоматическая регистрация Telegram приложения
- ✅ AI-анализ сообщений (мошенничество, агрессия, буллинг, груминг)
- ✅ AI-анализ файлов (malware, phishing, inappropriate)
- ✅ Автоматическое создание уведомлений при обнаружении угроз
- ✅ Все API endpoints для родительского контроля
- ✅ База данных с полной схемой
- ✅ Синхронизация данных между устройствами

### Android
- ✅ Поиск сессии Telegram на устройстве
- ✅ Автоматическая регистрация Telegram приложения
- ✅ GPS-трекинг в реальном времени
- ✅ Мониторинг использования приложений
- ✅ Система уведомлений о угрозах
- ✅ Dashboard для родителя
- ✅ Локальная БД (Room) для офлайн работы
- ✅ Автоматическая синхронизация с бекендом
- ✅ Все функции родительского контроля

---

## 🎯 Готово к использованию!

Все функции реализованы и интегрированы:
- ✅ AI-анализ сообщений и файлов
- ✅ Геолокация устройства
- ✅ Система уведомлений
- ✅ Родительский контроль
- ✅ Мониторинг Telegram
- ✅ Автоматическое обнаружение угроз

Приложение готово защищать детей в Telegram! 🛡️

