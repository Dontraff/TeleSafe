const sqlite3 = require('sqlite3').verbose();
const path = require('path');
const bcrypt = require('bcryptjs');

const dbPath = path.join(__dirname, 'database.sqlite');
const db = new sqlite3.Database(dbPath);

// Инициализация базы данных
db.serialize(() => {
  // Создание таблицы пользователей
  db.run(`
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      email TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL,
      name TEXT,
      role TEXT DEFAULT 'user',
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Создание таблицы сессий (опционально, для расширенной функциональности)
  db.run(`
    CREATE TABLE IF NOT EXISTS sessions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      token TEXT NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      expires_at DATETIME NOT NULL,
      FOREIGN KEY (user_id) REFERENCES users(id)
    )
  `);

  // Таблица тарифных планов
  db.run(`
    CREATE TABLE IF NOT EXISTS plans (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      slug TEXT UNIQUE NOT NULL,
      description TEXT,
      price_month INTEGER NOT NULL,
      price_6months INTEGER NOT NULL,
      price_year INTEGER NOT NULL,
      features TEXT NOT NULL,
      max_devices INTEGER DEFAULT 1,
      ai_analysis BOOLEAN DEFAULT 1,
      location_tracking BOOLEAN DEFAULT 0,
      app_blocking BOOLEAN DEFAULT 0,
      parent_control BOOLEAN DEFAULT 0,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Таблица подписок
  db.run(`
    CREATE TABLE IF NOT EXISTS subscriptions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      plan_id INTEGER NOT NULL,
      period TEXT NOT NULL,
      status TEXT DEFAULT 'pending',
      started_at DATETIME,
      expires_at DATETIME,
      trial_ends_at DATETIME,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (user_id) REFERENCES users(id),
      FOREIGN KEY (plan_id) REFERENCES plans(id)
    )
  `);

  // Таблица платежей
  db.run(`
    CREATE TABLE IF NOT EXISTS payments (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      subscription_id INTEGER NOT NULL,
      user_id INTEGER NOT NULL,
      amount INTEGER NOT NULL,
      currency TEXT DEFAULT 'RUB',
      yookassa_payment_id TEXT,
      status TEXT DEFAULT 'pending',
      payment_url TEXT,
      metadata TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      paid_at DATETIME,
      FOREIGN KEY (subscription_id) REFERENCES subscriptions(id),
      FOREIGN KEY (user_id) REFERENCES users(id)
    )
  `);

  // Создание индексов для оптимизации
  db.run(`CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id)`);
  db.run(`CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status)`);
  db.run(`CREATE INDEX IF NOT EXISTS idx_payments_user ON payments(user_id)`);
  db.run(`CREATE INDEX IF NOT EXISTS idx_payments_yookassa ON payments(yookassa_payment_id)`);
});

// Функции для работы с пользователями
const User = {
  async create(email, password, name = null) {
    const hashedPassword = await bcrypt.hash(password, 10);
    return new Promise((resolve, reject) => {
      db.run(
        'INSERT INTO users (email, password, name) VALUES (?, ?, ?)',
        [email, hashedPassword, name],
        function(err) {
          if (err) {
            if (err.message.includes('UNIQUE constraint failed')) {
              reject(new Error('Email already exists'));
            } else {
              reject(err);
            }
          } else {
            resolve({ id: this.lastID, email, name });
          }
        }
      );
    });
  },

  async findByEmail(email) {
    return new Promise((resolve, reject) => {
      db.get('SELECT * FROM users WHERE email = ?', [email], (err, row) => {
        if (err) {
          reject(err);
        } else {
          resolve(row);
        }
      });
    });
  },

  async findById(id) {
    return new Promise((resolve, reject) => {
      db.get('SELECT id, email, name, created_at FROM users WHERE id = ?', [id], (err, row) => {
        if (err) {
          reject(err);
        } else {
          resolve(row);
        }
      });
    });
  },

  async verifyPassword(password, hashedPassword) {
    return await bcrypt.compare(password, hashedPassword);
  }
};

// Функции для работы с тарифными планами
const Plan = {
  async findAll() {
    return new Promise((resolve, reject) => {
      db.all('SELECT * FROM plans ORDER BY id', (err, rows) => {
        if (err) {
          reject(err);
        } else {
          resolve(rows);
        }
      });
    });
  },

  async findBySlug(slug) {
    return new Promise((resolve, reject) => {
      db.get('SELECT * FROM plans WHERE slug = ?', [slug], (err, row) => {
        if (err) {
          reject(err);
        } else {
          resolve(row);
        }
      });
    });
  },

  async findById(id) {
    return new Promise((resolve, reject) => {
      db.get('SELECT * FROM plans WHERE id = ?', [id], (err, row) => {
        if (err) {
          reject(err);
        } else {
          resolve(row);
        }
      });
    });
  },

  async getPrice(planId, period) {
    const plan = await this.findById(planId);
    if (!plan) return null;
    
    switch (period) {
      case 'month': return plan.price_month;
      case '6months': return plan.price_6months;
      case 'year': return plan.price_year;
      default: return plan.price_month;
    }
  }
};

// Функции для работы с подписками
const Subscription = {
  async create(userId, planId, period) {
    const plan = await Plan.findById(planId);
    if (!plan) throw new Error('Plan not found');

    // Рассчитываем даты
    const now = new Date();
    const trialEnds = new Date(now);
    trialEnds.setDate(trialEnds.getDate() + 14); // 14 дней пробного периода

    let expiresAt = new Date(now);
    switch (period) {
      case 'month':
        expiresAt.setMonth(expiresAt.getMonth() + 1);
        break;
      case '6months':
        expiresAt.setMonth(expiresAt.getMonth() + 6);
        break;
      case 'year':
        expiresAt.setFullYear(expiresAt.getFullYear() + 1);
        break;
    }

    return new Promise((resolve, reject) => {
      db.run(
        `INSERT INTO subscriptions (user_id, plan_id, period, status, trial_ends_at, expires_at, started_at) 
         VALUES (?, ?, ?, 'pending', ?, ?, ?)`,
        [userId, planId, period, trialEnds.toISOString(), expiresAt.toISOString(), now.toISOString()],
        function(err) {
          if (err) {
            reject(err);
          } else {
            resolve({ id: this.lastID, user_id: userId, plan_id: planId, period, status: 'pending' });
          }
        }
      );
    });
  },

  async findByUserId(userId) {
    return new Promise((resolve, reject) => {
      db.all(
        `SELECT s.*, p.name as plan_name, p.slug as plan_slug, p.price_month, p.price_6months, p.price_year 
         FROM subscriptions s 
         JOIN plans p ON s.plan_id = p.id 
         WHERE s.user_id = ? 
         ORDER BY s.created_at DESC`,
        [userId],
        (err, rows) => {
          if (err) {
            reject(err);
          } else {
            resolve(rows);
          }
        }
      );
    });
  },

  async findActiveByUserId(userId) {
    return new Promise((resolve, reject) => {
      db.get(
        `SELECT s.*, p.name as plan_name, p.slug as plan_slug, p.price_month, p.price_6months, p.price_year,
                p.features, p.max_devices, p.ai_analysis, p.location_tracking, p.app_blocking, p.parent_control
         FROM subscriptions s 
         JOIN plans p ON s.plan_id = p.id 
         WHERE s.user_id = ? AND s.status = 'active' 
         ORDER BY s.expires_at DESC 
         LIMIT 1`,
        [userId],
        (err, row) => {
          if (err) {
            reject(err);
          } else {
            resolve(row);
          }
        }
      );
    });
  },

  async findById(id) {
    return new Promise((resolve, reject) => {
      db.get(
        `SELECT s.*, p.name as plan_name, p.slug as plan_slug 
         FROM subscriptions s 
         JOIN plans p ON s.plan_id = p.id 
         WHERE s.id = ?`,
        [id],
        (err, row) => {
          if (err) {
            reject(err);
          } else {
            resolve(row);
          }
        }
      );
    });
  },

  async activate(id) {
    return new Promise((resolve, reject) => {
      db.run(
        'UPDATE subscriptions SET status = ?, started_at = ? WHERE id = ?',
        ['active', new Date().toISOString(), id],
        function(err) {
          if (err) {
            reject(err);
          } else {
            resolve({ id, status: 'active' });
          }
        }
      );
    });
  },

  async updateStatus(id, status) {
    return new Promise((resolve, reject) => {
      db.run('UPDATE subscriptions SET status = ? WHERE id = ?', [status, id], function(err) {
        if (err) {
          reject(err);
        } else {
          resolve({ id, status });
        }
      });
    });
  }
};

// Функции для работы с платежами
const Payment = {
  async create(subscriptionId, userId, amount, yookassaPaymentId, paymentUrl, metadata = {}) {
    return new Promise((resolve, reject) => {
      db.run(
        `INSERT INTO payments (subscription_id, user_id, amount, yookassa_payment_id, payment_url, metadata) 
         VALUES (?, ?, ?, ?, ?, ?)`,
        [subscriptionId, userId, amount, yookassaPaymentId, paymentUrl, JSON.stringify(metadata)],
        function(err) {
          if (err) {
            reject(err);
          } else {
            resolve({ id: this.lastID, subscription_id: subscriptionId, amount, status: 'pending' });
          }
        }
      );
    });
  },

  async findByYookassaId(yookassaPaymentId) {
    return new Promise((resolve, reject) => {
      db.get('SELECT * FROM payments WHERE yookassa_payment_id = ?', [yookassaPaymentId], (err, row) => {
        if (err) {
          reject(err);
        } else {
          resolve(row);
        }
      });
    });
  },

  async findByUserId(userId) {
    return new Promise((resolve, reject) => {
      db.all(
        `SELECT p.*, s.plan_id, pl.name as plan_name 
         FROM payments p 
         JOIN subscriptions s ON p.subscription_id = s.id 
         JOIN plans pl ON s.plan_id = pl.id 
         WHERE p.user_id = ? 
         ORDER BY p.created_at DESC`,
        [userId],
        (err, rows) => {
          if (err) {
            reject(err);
          } else {
            resolve(rows);
          }
        }
      );
    });
  },

  async updateStatus(yookassaPaymentId, status, paidAt = null) {
    return new Promise((resolve, reject) => {
      const updateQuery = paidAt
        ? 'UPDATE payments SET status = ?, paid_at = ? WHERE yookassa_payment_id = ?'
        : 'UPDATE payments SET status = ? WHERE yookassa_payment_id = ?';
      const params = paidAt ? [status, paidAt, yookassaPaymentId] : [status, yookassaPaymentId];

      db.run(updateQuery, params, function(err) {
        if (err) {
          reject(err);
        } else {
          resolve({ yookassa_payment_id: yookassaPaymentId, status });
        }
      });
    });
  }
};

// Инициализация тарифов при первом запуске
function initPlans() {
  db.get('SELECT COUNT(*) as count FROM plans', (err, row) => {
    if (err) {
      console.error('Error checking plans:', err);
      return;
    }

    if (row.count === 0) {
      const plans = [
        {
          name: 'Базовая защита',
          slug: 'basic',
          description: 'Для индивидуального использования',
          price_month: 180,
          price_6months: 900,
          price_year: 1510,
          features: JSON.stringify([
            'Уведомления об угрозах',
            'Проверка файлов и ссылок',
            'Анализ сообщений с помощью ИИ',
            'Минимальные настройки',
            'Круглосуточная работа'
          ]),
          max_devices: 1,
          ai_analysis: 1,
          location_tracking: 0,
          app_blocking: 0,
          parent_control: 0
        },
        {
          name: 'Защита семьи',
          slug: 'family',
          description: 'Для детей и близких',
          price_month: 240,
          price_6months: 1200,
          price_year: 2020,
          features: JSON.stringify([
            'Всё из тарифа «Базовая защита»',
            'Уведомления родителям о рисках',
            'Повышенный уровень защиты',
            'Функции семейной безопасности',
            'Прозрачная настройка с согласием',
            'До 5 защищённых аккаунтов',
            'GPS-трекинг',
            'Родительский контроль',
            'Блокировка приложений'
          ]),
          max_devices: 5,
          ai_analysis: 1,
          location_tracking: 1,
          app_blocking: 1,
          parent_control: 1
        }
      ];

      const stmt = db.prepare(`
        INSERT INTO plans (name, slug, description, price_month, price_6months, price_year, 
                          features, max_devices, ai_analysis, location_tracking, app_blocking, parent_control)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      `);

      plans.forEach(plan => {
        stmt.run(
          plan.name,
          plan.slug,
          plan.description,
          plan.price_month,
          plan.price_6months,
          plan.price_year,
          plan.features,
          plan.max_devices,
          plan.ai_analysis,
          plan.location_tracking,
          plan.app_blocking,
          plan.parent_control
        );
      });

      stmt.finalize();
      console.log('Plans initialized successfully');
    }
  });
}

// Запуск инициализации планов
setTimeout(initPlans, 1000);

module.exports = { db, User, Plan, Subscription, Payment };

