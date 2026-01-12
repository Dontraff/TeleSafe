const express = require('express');
const cors = require('cors');
const morgan = require('morgan');
const authRoutes = require('./routes/auth');
const subscriptionRoutes = require('./routes/subscriptions');
const paymentRoutes = require('./routes/payments');
const { authenticateToken } = require('./middleware/auth');

const app = express();
const PORT = process.env.PORT || 5000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Логирование запросов (формат: время, IP, метод, путь, статус, длительность)
morgan.token('timestamp', () => new Date().toISOString());
morgan.token('remote-ip', (req) => req.ip || req.connection?.remoteAddress || '-');
morgan.token('ua-short', (req) => (req.headers['user-agent'] || '').split(' ')[0]);
app.use(
  morgan(':timestamp :remote-ip ":method :url" :status :res[content-length] - :response-time ms ":ua-short"'),
);

// API Routes
app.use('/api/auth', authRoutes);
app.use('/api/subscriptions', subscriptionRoutes);
app.use('/api/payments', paymentRoutes);

// Защищенный маршрут для примера
app.get('/api/profile', authenticateToken, (req, res) => {
  res.json({
    message: 'This is a protected route',
    user: req.user
  });
});

// Health check
app.get('/api/health', (req, res) => {
  res.json({ status: 'OK', timestamp: new Date().toISOString() });
});

// Обработка ошибок
app.use((err, req, res, next) => {
  console.error(`[ERROR] ${new Date().toISOString()} ${req.method} ${req.originalUrl}`);
  if (err && err.stack) {
    console.error(err.stack);
  } else {
    console.error(err);
  }
  res.status(err.status || 500).json({
    error: err.message || 'Internal server error'
  });
});

// Запуск сервера
app.listen(PORT, () => {
  console.log(`Server is running on http://localhost:${PORT}`);
});

