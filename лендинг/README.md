
  # Landing Page for TeleSafe

  This is a code bundle for Landing Page for TeleSafe. The original project is available at https://www.figma.com/design/ULNiA89U3Vpkwc7SAV9xvN/Landing-Page-for-TeleSafe.

  ## Возможности

  - 🎨 Современный лендинг с адаптивным дизайном
  - 🔐 Полноценная система аутентификации (регистрация и вход)
  - 💾 База данных SQLite для хранения пользователей
  - 🛡️ Защищенные маршруты с JWT токенами
  - 📱 Личный кабинет пользователя

  ## Установка

  1. Установите зависимости:
  ```bash
  npm install
  ```

  2. (Опционально) Создайте файл `.env` в корне проекта:
  ```
  VITE_API_URL=http://localhost:5000/api
  JWT_SECRET=your-secret-key-change-in-production
  PORT=5000
  ```

  ## Запуск

  ### Самый простой способ (Windows):
  Дважды кликните на `start.bat` - скрипт автоматически установит зависимости и запустит оба сервера

  ### Запуск frontend и backend одновременно:
  ```bash
  npm run dev:full
  ```
  Или используйте `start.bat` на Windows

  ### Запуск только frontend:
  ```bash
  npm run dev
  ```
  Frontend будет доступен на http://localhost:3000

  ### Запуск только backend:
  ```bash
  npm run server
  ```
  Backend API будет доступен на http://localhost:5000

  ### Если проблемы с установкой:
  См. файл `УСТАНОВКА.md` для подробных инструкций по решению проблем

  ## Структура проекта

  ```
  ├── server/              # Backend сервер
  │   ├── index.js        # Главный файл сервера
  │   ├── database.js     # Настройка базы данных
  │   ├── routes/         # API маршруты
  │   └── middleware/     # Middleware для аутентификации
  ├── src/
  │   ├── components/     # React компоненты
  │   │   ├── Auth/       # Компоненты аутентификации
  │   │   └── ui/         # UI компоненты
  │   ├── contexts/       # React контексты
  │   ├── lib/            # Утилиты и API клиент
  │   └── pages/          # Страницы приложения
  └── package.json
  ```

  ## API Endpoints

  - `POST /api/auth/register` - Регистрация нового пользователя
  - `POST /api/auth/login` - Вход в систему
  - `GET /api/auth/me` - Получение информации о текущем пользователе
  - `GET /api/profile` - Защищенный маршрут (требует аутентификации)

  ## Использование

  1. Откройте приложение в браузере
  2. Нажмите "Регистрация" для создания нового аккаунта
  3. Введите email и пароль (минимум 6 символов)
  4. После регистрации вы будете автоматически перенаправлены в личный кабинет
  5. Для входа используйте кнопку "Войти" и введите свои данные

  ## База данных

  База данных SQLite создается автоматически при первом запуске сервера в файле `server/database.sqlite`.

  Таблицы:
  - `users` - информация о пользователях
  - `sessions` - сессии пользователей (для расширенной функциональности)
  