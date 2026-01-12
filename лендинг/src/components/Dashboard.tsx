import { useAuth } from '../contexts/AuthContext';
import { Button } from './ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { useNavigate } from 'react-router-dom';
import { LogOut, User, CreditCard, Calendar, CheckCircle, XCircle, AlertCircle, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { api, Subscription, PaymentHistoryItem } from '../lib/api';
import { toast } from 'sonner';
import { Link } from 'react-router-dom';

export function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [paymentHistory, setPaymentHistory] = useState<PaymentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSubscriptionData();
  }, []);

  const loadSubscriptionData = async () => {
    try {
      const [subscriptionRes, historyRes] = await Promise.all([
        api.getCurrentSubscription(),
        api.getPaymentHistory().catch(() => ({ ok: true, payments: [] }))
      ]);

      setSubscription(subscriptionRes.subscription);
      setPaymentHistory(historyRes.payments || []);
    } catch (error) {
      toast.error('Ошибка загрузки данных');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'active':
        return (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
            <CheckCircle className="h-3 w-3" />
            Активна
          </span>
        );
      case 'pending':
        return (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
            <AlertCircle className="h-3 w-3" />
            Ожидает оплаты
          </span>
        );
      case 'expired':
        return (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
            <XCircle className="h-3 w-3" />
            Истекла
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-800">
            {status}
          </span>
        );
    }
  };

  const getPrice = () => {
    if (!subscription) return 0;
    switch (subscription.period) {
      case 'month':
        return subscription.price_month || 0;
      case '6months':
        return subscription.price_6months || 0;
      case 'year':
        return subscription.price_year || 0;
      default:
        return 0;
    }
  };

  const getPeriodLabel = () => {
    if (!subscription) return '';
    switch (subscription.period) {
      case 'month':
        return '1 месяц';
      case '6months':
        return '6 месяцев';
      case 'year':
        return '1 год';
      default:
        return subscription.period;
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-cyan-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white p-4">
      <div className="max-w-4xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">Личный кабинет</h1>
          <Button onClick={handleLogout} variant="outline">
            <LogOut className="mr-2 h-4 w-4" />
            Выйти
          </Button>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {/* Информация о пользователе */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <User className="h-5 w-5" />
                Информация о пользователе
              </CardTitle>
              <CardDescription>
                Ваши данные профиля
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="text-sm text-muted-foreground">Email</p>
                <p className="text-lg font-medium">{user?.email}</p>
              </div>
              {user?.name && (
                <div>
                  <p className="text-sm text-muted-foreground">Имя</p>
                  <p className="text-lg font-medium">{user.name}</p>
                </div>
              )}
              {user?.created_at && (
                <div>
                  <p className="text-sm text-muted-foreground">Дата регистрации</p>
                  <p className="text-lg font-medium">
                    {new Date(user.created_at).toLocaleDateString('ru-RU')}
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Подписка */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="h-5 w-5" />
                Подписка
              </CardTitle>
              <CardDescription>
                Информация о вашей подписке
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {subscription ? (
                <>
                  <div>
                    <p className="text-sm text-muted-foreground">Тариф</p>
                    <p className="text-lg font-medium">{subscription.plan_name}</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Период</p>
                    <p className="text-lg font-medium">{getPeriodLabel()}</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Статус</p>
                    <div className="mt-1">
                      {getStatusBadge(subscription.status)}
                    </div>
                  </div>
                  {subscription.days_remaining !== undefined && subscription.days_remaining > 0 && (
                    <div>
                      <p className="text-sm text-muted-foreground">Дней осталось</p>
                      <p className="text-lg font-medium">{subscription.days_remaining}</p>
                    </div>
                  )}
                  {subscription.expires_at && (
                    <div>
                      <p className="text-sm text-muted-foreground">Истекает</p>
                      <p className="text-lg font-medium">
                        {new Date(subscription.expires_at).toLocaleDateString('ru-RU')}
                      </p>
                    </div>
                  )}
                  {subscription.status === 'pending' && (
                    <Link to={`/payment/${subscription.id}`}>
                      <Button className="w-full bg-gradient-to-r from-cyan-500 to-blue-600">
                        Оплатить подписку
                      </Button>
                    </Link>
                  )}
                  {subscription.status === 'expired' && (
                    <Link to="/">
                      <Button className="w-full bg-gradient-to-r from-cyan-500 to-blue-600">
                        Продлить подписку
                      </Button>
                    </Link>
                  )}
                </>
              ) : (
                <div className="text-center py-4">
                  <p className="text-muted-foreground mb-4">У вас нет активной подписки</p>
                  <Link to="/">
                    <Button className="bg-gradient-to-r from-cyan-500 to-blue-600">
                      Выбрать тариф
                    </Button>
                  </Link>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* История платежей */}
        {paymentHistory.length > 0 && (
          <Card className="mt-6">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5" />
                История платежей
              </CardTitle>
              <CardDescription>
                Все ваши платежи
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {paymentHistory.map((payment) => (
                  <div
                    key={payment.id}
                    className="flex justify-between items-center p-4 border rounded-lg"
                  >
                    <div>
                      <p className="font-medium">{payment.plan_name || 'Подписка'}</p>
                      <p className="text-sm text-muted-foreground">
                        {new Date(payment.created_at).toLocaleDateString('ru-RU', {
                          year: 'numeric',
                          month: 'long',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit'
                        })}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold">{payment.amount}₽</p>
                      <p className="text-sm text-muted-foreground">
                        {payment.status === 'succeeded' ? 'Оплачено' : payment.status}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

