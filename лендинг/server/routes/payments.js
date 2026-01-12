const express = require('express');
const router = express.Router();
const { Subscription, Payment } = require('../database');
const { authenticateToken } = require('../middleware/auth');
const { createPayment, getPayment, verifyWebhookSignature } = require('../services/yookassa');
const { Plan } = require('../database');

// Создание платежа
router.post('/create', authenticateToken, async (req, res) => {
  try {
    const { subscriptionId } = req.body;

    if (!subscriptionId) {
      return res.status(400).json({ ok: false, error: 'subscriptionId is required' });
    }

    // Получаем подписку
    const subscription = await Subscription.findById(subscriptionId);
    if (!subscription) {
      return res.status(404).json({ ok: false, error: 'Subscription not found' });
    }

    // Проверяем, что подписка принадлежит пользователю
    if (subscription.user_id !== req.user.userId) {
      return res.status(403).json({ ok: false, error: 'Access denied' });
    }

    // Получаем план и цену
    const plan = await Plan.findById(subscription.plan_id);
    const amount = await Plan.getPrice(subscription.plan_id, subscription.period);

    if (!amount) {
      return res.status(400).json({ ok: false, error: 'Invalid plan or period' });
    }

    // URL для возврата после оплаты
    const returnUrl = `${req.protocol}://${req.get('host')}/payment/success?subscriptionId=${subscriptionId}`;
    const description = `Оплата подписки ${plan.name} на ${subscription.period === 'month' ? '1 месяц' : subscription.period === '6months' ? '6 месяцев' : '1 год'}`;

    // Создаем платеж в ЮKassa
    const payment = await createPayment(
      amount,
      description,
      returnUrl,
      {
        subscription_id: subscriptionId,
        user_id: req.user.userId,
        plan_id: plan.id,
        period: subscription.period
      }
    );

    // Сохраняем платеж в БД
    const paymentRecord = await Payment.create(
      subscriptionId,
      req.user.userId,
      amount,
      payment.id,
      payment.confirmation_url,
      {
        description,
        plan_name: plan.name,
        period: subscription.period
      }
    );

    res.json({
      ok: true,
      payment: {
        id: paymentRecord.id,
        yookassa_payment_id: payment.id,
        amount,
        status: payment.status,
        payment_url: payment.confirmation_url
      }
    });
  } catch (error) {
    console.error('Error creating payment:', error);
    res.status(500).json({ ok: false, error: error.message || 'Internal server error' });
  }
});

// Webhook от ЮKassa для обработки платежей
router.post('/webhook', express.raw({ type: 'application/json' }), async (req, res) => {
  try {
    const signature = req.headers['x-yookassa-signature'];
    const body = req.body;

    // Проверяем подпись (в продакшене)
    if (!verifyWebhookSignature(body, signature)) {
      console.error('Invalid webhook signature');
      return res.status(401).json({ ok: false, error: 'Invalid signature' });
    }

    let event;
    try {
      event = JSON.parse(body);
    } catch (e) {
      return res.status(400).json({ ok: false, error: 'Invalid JSON' });
    }

    // Обрабатываем только события платежа
    if (event.type === 'payment.succeeded' || event.type === 'payment.canceled') {
      const paymentData = event.object;
      const yookassaPaymentId = paymentData.id;

      // Находим платеж в БД
      const payment = await Payment.findByYookassaId(yookassaPaymentId);
      if (!payment) {
        console.error('Payment not found:', yookassaPaymentId);
        return res.status(404).json({ ok: false, error: 'Payment not found' });
      }

      // Обновляем статус платежа
      const status = event.type === 'payment.succeeded' ? 'succeeded' : 'canceled';
      const paidAt = event.type === 'payment.succeeded' ? new Date().toISOString() : null;

      await Payment.updateStatus(yookassaPaymentId, status, paidAt);

      // Если платеж успешен, активируем подписку
      if (event.type === 'payment.succeeded') {
        await Subscription.activate(payment.subscription_id);
      }

      res.json({ ok: true, message: 'Webhook processed' });
    } else {
      res.json({ ok: true, message: 'Event type not processed' });
    }
  } catch (error) {
    console.error('Error processing webhook:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

// История платежей пользователя
router.get('/history', authenticateToken, async (req, res) => {
  try {
    const payments = await Payment.findByUserId(req.user.userId);
    const formatted = payments.map(payment => ({
      id: payment.id,
      amount: payment.amount,
      currency: payment.currency,
      status: payment.status,
      plan_name: payment.plan_name,
      created_at: payment.created_at,
      paid_at: payment.paid_at
    }));

    res.json({ ok: true, payments: formatted });
  } catch (error) {
    console.error('Error fetching payment history:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

// Проверка статуса платежа
router.get('/status/:paymentId', authenticateToken, async (req, res) => {
  try {
    const { paymentId } = req.params;
    const payment = await Payment.findByYookassaId(paymentId);

    if (!payment || payment.user_id !== req.user.userId) {
      return res.status(404).json({ ok: false, error: 'Payment not found' });
    }

    // Обновляем статус из ЮKassa
    try {
      const yookassaPayment = await getPayment(paymentId);
      if (yookassaPayment.status !== payment.status) {
        const status = yookassaPayment.status === 'succeeded' ? 'succeeded' : 
                      yookassaPayment.status === 'canceled' ? 'canceled' : 'pending';
        const paidAt = yookassaPayment.status === 'succeeded' ? new Date().toISOString() : null;
        
        await Payment.updateStatus(paymentId, status, paidAt);
        
        if (status === 'succeeded') {
          await Subscription.activate(payment.subscription_id);
        }
        
        payment.status = status;
        payment.paid_at = paidAt;
      }
    } catch (error) {
      console.error('Error updating payment status from YooKassa:', error);
    }

    res.json({ ok: true, payment: {
      id: payment.id,
      amount: payment.amount,
      status: payment.status,
      created_at: payment.created_at,
      paid_at: payment.paid_at
    }});
  } catch (error) {
    console.error('Error checking payment status:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

module.exports = router;

