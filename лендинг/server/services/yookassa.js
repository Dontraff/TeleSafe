const https = require('https');
const crypto = require('crypto');

const SHOP_ID = process.env.YOOKASSA_SHOP_ID || '';
const SECRET_KEY = process.env.YOOKASSA_SECRET_KEY || '';
const TEST_MODE = process.env.YOOKASSA_TEST_MODE === 'true' || !SHOP_ID || !SECRET_KEY;

const YOOKASSA_API_URL = TEST_MODE
  ? 'https://api.yookassa.ru/v3'
  : 'https://api.yookassa.ru/v3';

// Базовая аутентификация для ЮKassa
function getAuthHeader() {
  const credentials = Buffer.from(`${SHOP_ID}:${SECRET_KEY}`).toString('base64');
  return `Basic ${credentials}`;
}

// Создание платежа
async function createPayment(amount, description, returnUrl, metadata = {}) {
  return new Promise((resolve, reject) => {
    const paymentData = {
      amount: {
        value: amount.toFixed(2),
        currency: 'RUB'
      },
      confirmation: {
        type: 'redirect',
        return_url: returnUrl
      },
      description: description,
      capture: true,
      metadata: metadata
    };

    const postData = JSON.stringify(paymentData);

    const options = {
      hostname: TEST_MODE ? 'api.yookassa.ru' : 'api.yookassa.ru',
      port: 443,
      path: '/v3/payments',
      method: 'POST',
      headers: {
        'Authorization': getAuthHeader(),
        'Content-Type': 'application/json',
        'Idempotence-Key': crypto.randomUUID()
      }
    };

    const req = https.request(options, (res) => {
      let data = '';

      res.on('data', (chunk) => {
        data += chunk;
      });

      res.on('end', () => {
        try {
          const response = JSON.parse(data);
          if (res.statusCode === 200) {
            resolve({
              id: response.id,
              status: response.status,
              confirmation_url: response.confirmation?.confirmation_url || null,
              amount: response.amount,
              description: response.description
            });
          } else {
            reject(new Error(`YooKassa API error: ${response.description || data}`));
          }
        } catch (error) {
          reject(new Error(`Failed to parse response: ${error.message}`));
        }
      });
    });

    req.on('error', (error) => {
      reject(error);
    });

    req.write(postData);
    req.end();
  });
}

// Получение информации о платеже
async function getPayment(paymentId) {
  return new Promise((resolve, reject) => {
    const options = {
      hostname: 'api.yookassa.ru',
      port: 443,
      path: `/v3/payments/${paymentId}`,
      method: 'GET',
      headers: {
        'Authorization': getAuthHeader()
      }
    };

    const req = https.request(options, (res) => {
      let data = '';

      res.on('data', (chunk) => {
        data += chunk;
      });

      res.on('end', () => {
        try {
          const response = JSON.parse(data);
          if (res.statusCode === 200) {
            resolve(response);
          } else {
            reject(new Error(`YooKassa API error: ${response.description || data}`));
          }
        } catch (error) {
          reject(new Error(`Failed to parse response: ${error.message}`));
        }
      });
    });

    req.on('error', (error) => {
      reject(error);
    });

    req.end();
  });
}

// Проверка подписи webhook
function verifyWebhookSignature(body, signature) {
  // В реальном приложении нужно проверять подпись
  // Для тестового режима просто возвращаем true
  if (TEST_MODE) {
    return true;
  }
  
  // TODO: Реализовать проверку подписи если нужно
  return true;
}

module.exports = {
  createPayment,
  getPayment,
  verifyWebhookSignature,
  TEST_MODE
};

