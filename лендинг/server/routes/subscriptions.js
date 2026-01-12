const express = require('express');
const router = express.Router();
const { Plan, Subscription } = require('../database');
const { authenticateToken } = require('../middleware/auth');

// Получить все доступные тарифы
router.get('/plans', async (req, res) => {
  try {
    const plans = await Plan.findAll();
    const formattedPlans = plans.map(plan => ({
      ...plan,
      features: JSON.parse(plan.features || '[]')
    }));
    res.json({ ok: true, plans: formattedPlans });
  } catch (error) {
    console.error('Error fetching plans:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

// Получить текущую активную подписку пользователя
router.get('/current', authenticateToken, async (req, res) => {
  try {
    const subscription = await Subscription.findActiveByUserId(req.user.userId);
    
    if (!subscription) {
      return res.json({ 
        ok: true, 
        subscription: null,
        message: 'No active subscription'
      });
    }

    // Проверяем, не истекла ли подписка
    const now = new Date();
    const expiresAt = new Date(subscription.expires_at);
    const trialEndsAt = subscription.trial_ends_at ? new Date(subscription.trial_ends_at) : null;

    let status = subscription.status;
    
    // Если подписка активна, но пробный период истек или подписка истекла
    if (status === 'active') {
      if (trialEndsAt && now > trialEndsAt && subscription.status === 'pending') {
        status = 'trial_expired';
      } else if (now > expiresAt) {
        status = 'expired';
        await Subscription.updateStatus(subscription.id, 'expired');
      }
    }

    const result = {
      ...subscription,
      status,
      features: JSON.parse(subscription.features || '[]'),
      is_trial_active: trialEndsAt && now < trialEndsAt,
      days_remaining: Math.max(0, Math.ceil((expiresAt - now) / (1000 * 60 * 60 * 24)))
    };

    res.json({ ok: true, subscription: result });
  } catch (error) {
    console.error('Error fetching current subscription:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

// Получить все подписки пользователя
router.get('/all', authenticateToken, async (req, res) => {
  try {
    const subscriptions = await Subscription.findByUserId(req.user.userId);
    const formatted = subscriptions.map(sub => ({
      ...sub,
      features: sub.features ? JSON.parse(sub.features) : []
    }));
    res.json({ ok: true, subscriptions: formatted });
  } catch (error) {
    console.error('Error fetching subscriptions:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

// Получить доступные функции по текущей подписке
router.get('/features', authenticateToken, async (req, res) => {
  try {
    const subscription = await Subscription.findActiveByUserId(req.user.userId);
    
    if (!subscription) {
      return res.json({
        ok: true,
        features: {
          ai_analysis: false,
          location_tracking: false,
          app_blocking: false,
          parent_control: false,
          max_devices: 0
        },
        message: 'No active subscription'
      });
    }

    // Проверяем статус подписки
    const now = new Date();
    const expiresAt = new Date(subscription.expires_at);
    const trialEndsAt = subscription.trial_ends_at ? new Date(subscription.trial_ends_at) : null;
    
    const isActive = subscription.status === 'active' && now < expiresAt;
    const isTrialActive = trialEndsAt && now < trialEndsAt;

    if (!isActive && !isTrialActive) {
      return res.json({
        ok: true,
        features: {
          ai_analysis: false,
          location_tracking: false,
          app_blocking: false,
          parent_control: false,
          max_devices: 0
        },
        message: 'Subscription expired'
      });
    }

    res.json({
      ok: true,
      features: {
        ai_analysis: Boolean(subscription.ai_analysis),
        location_tracking: Boolean(subscription.location_tracking),
        app_blocking: Boolean(subscription.app_blocking),
        parent_control: Boolean(subscription.parent_control),
        max_devices: subscription.max_devices || 0
      },
      plan: {
        name: subscription.plan_name,
        slug: subscription.plan_slug
      },
      is_trial: isTrialActive
    });
  } catch (error) {
    console.error('Error fetching features:', error);
    res.status(500).json({ ok: false, error: 'Internal server error' });
  }
});

module.exports = router;

