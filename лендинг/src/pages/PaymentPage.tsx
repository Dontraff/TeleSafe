import { useState, useEffect } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { toast } from 'sonner';
import { api, Subscription } from '../lib/api';
import { CreditCard, CheckCircle, XCircle, Loader2, ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';

export function PaymentPage() {
  const { subscriptionId } = useParams<{ subscriptionId: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [paymentUrl, setPaymentUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!subscriptionId) {
      toast.error('Не указан ID подписки');
      navigate('/dashboard');
      return;
    }

    loadSubscription();
    
    // Проверяем, не пришли ли мы с успешной оплатой
    const success = searchParams.get('success');
    if (success === 'true') {
      checkPaymentStatus();
    }
  }, [subscriptionId, searchParams]);

  const loadSubscription = async () => {
    try {
      const { subscription } = await api.getCurrentSubscription();
      if (subscription && subscription.id === Number(subscriptionId)) {
        setSubscription(subscription);
        
        // Если подписка уже активна, перенаправляем на dashboard
        if (subscription.status === 'active') {
          toast.success('Подписка уже активирована!');
          navigate('/dashboard');
          return;
        }
      } else {
        toast.error('Подписка не найдена');
        navigate('/dashboard');
      }
    } catch (error) {
      toast.error('Ошибка загрузки подписки');
      navigate('/dashboard');
    } finally {
      setLoading(false);
    }
  };

  const checkPaymentStatus = async () => {
    // Обновляем информацию о подписке после успешной оплаты
    setTimeout(() => {
      loadSubscription();
      navigate('/dashboard');
    }, 2000);
  };

  const handleCreatePayment = async () => {
    if (!subscriptionId) return;

    setProcessing(true);
    try {
      const { payment } = await api.createPayment(Number(subscriptionId));
      
      if (payment.payment_url) {
        setPaymentUrl(payment.payment_url);
        // Перенаправляем на страницу оплаты ЮKassa
        window.location.href = payment.payment_url;
      } else {
        toast.error('Не удалось получить ссылку на оплату');
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Ошибка создания платежа');
    } finally {
      setProcessing(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-cyan-600" />
      </div>
    );
  }

  if (!subscription) {
    return null;
  }

  const getPrice = () => {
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

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white p-4">
      <div className="max-w-2xl mx-auto">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
        >
          <ArrowLeft className="h-4 w-4" />
          Вернуться в личный кабинет
        </Link>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CreditCard className="h-5 w-5" />
              Оплата подписки
            </CardTitle>
            <CardDescription>
              Завершите оплату для активации подписки
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Информация о подписке */}
            <div className="p-4 bg-slate-50 rounded-lg space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-slate-600">Тариф:</span>
                <span className="font-semibold text-slate-900">{subscription.plan_name}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-600">Период:</span>
                <span className="font-semibold text-slate-900">{getPeriodLabel()}</span>
              </div>
              <div className="border-t pt-3 flex justify-between items-center">
                <span className="text-lg font-semibold text-slate-900">К оплате:</span>
                <span className="text-2xl font-bold text-slate-900">
                  {getPrice().toLocaleString('ru-RU')}₽
                </span>
              </div>
            </div>

            {/* Статус */}
            {subscription.status === 'pending' && (
              <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg">
                <div className="flex items-center gap-2 text-amber-800">
                  <Loader2 className="h-5 w-5 animate-spin" />
                  <span className="font-medium">Ожидает оплаты</span>
                </div>
                <p className="text-sm text-amber-700 mt-2">
                  Подписка будет активирована автоматически после успешной оплаты
                </p>
              </div>
            )}

            {subscription.status === 'active' && (
              <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
                <div className="flex items-center gap-2 text-green-800">
                  <CheckCircle className="h-5 w-5" />
                  <span className="font-medium">Подписка активна</span>
                </div>
                {subscription.days_remaining && (
                  <p className="text-sm text-green-700 mt-2">
                    Осталось дней: {subscription.days_remaining}
                  </p>
                )}
              </div>
            )}

            {/* Кнопка оплаты */}
            {subscription.status === 'pending' && (
              <Button
                onClick={handleCreatePayment}
                disabled={processing}
                className="w-full bg-gradient-to-r from-cyan-500 to-blue-600 text-white py-6 text-lg"
                size="lg"
              >
                {processing ? (
                  <>
                    <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                    Создание платежа...
                  </>
                ) : (
                  <>
                    <CreditCard className="mr-2 h-5 w-5" />
                    Оплатить {getPrice().toLocaleString('ru-RU')}₽
                  </>
                )}
              </Button>
            )}

            {/* Информация */}
            <div className="text-center text-sm text-slate-500 space-y-2">
              <p>
                После нажатия кнопки вы будете перенаправлены на страницу оплаты ЮKassa
              </p>
              <p>
                Первые 14 дней — бесплатно. Подписка активируется после успешной оплаты
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

