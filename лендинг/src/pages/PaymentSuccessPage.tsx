import { useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { CheckCircle, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

export function PaymentSuccessPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const subscriptionId = searchParams.get('subscriptionId');

  useEffect(() => {
    // Показываем успешное сообщение и перенаправляем
    toast.success('Оплата успешно завершена! Подписка активирована.');
    
    setTimeout(() => {
      navigate('/dashboard');
    }, 3000);
  }, [navigate]);

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white flex items-center justify-center p-4">
      <Card className="max-w-md w-full">
        <CardHeader className="text-center">
          <div className="mx-auto w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mb-4">
            <CheckCircle className="h-8 w-8 text-green-600" />
          </div>
          <CardTitle className="text-2xl">Оплата успешна!</CardTitle>
          <CardDescription>
            Ваша подписка активирована и готова к использованию
          </CardDescription>
        </CardHeader>
        <CardContent className="text-center space-y-4">
          <div className="flex items-center justify-center gap-2 text-slate-600">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Перенаправление в личный кабинет...</span>
          </div>
          <Button
            onClick={() => navigate('/dashboard')}
            className="w-full bg-gradient-to-r from-cyan-500 to-blue-600"
          >
            Перейти в личный кабинет
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

