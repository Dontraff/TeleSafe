import { useState } from 'react';
import { ChevronDown } from 'lucide-react';

export function FAQ() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  const faqs = [
    {
      question: 'TeleSafe читает мои сообщения?',
      answer: 'Нет. TeleSafe не читает и не сохраняет содержание ваших сообщений. Искусственный интеллект анализирует только признаки и паттерны, которые характерны для угроз — например, структуру текста, ссылки, типы файлов. Никто из сотрудников не имеет доступа к вашей переписке.'
    },
    {
      question: 'Как ИИ понимает, что сообщение опасное?',
      answer: 'Искусственный интеллект обучен на миллионах примеров мошеннических схем, фишинга и социальной инженерии. Он распознаёт характерные признаки: давление, срочность, необычные просьбы о деньгах или данных, подозрительные ссылки и файлы. Система постоянно обучается и улучшается.'
    },
    {
      question: 'Подходит ли сервис для детей?',
      answer: 'Да, тариф «Защита семьи» специально создан для защиты детей и подростков. Родители получают уведомления о потенциальных рисках, при этом дети знают о работе защиты. Мы за прозрачность и доверие в семье — настройка происходит с согласия всех участников.'
    },
    {
      question: 'Можно ли отключить защиту?',
      answer: 'Конечно. Вы можете в любой момент приостановить работу TeleSafe, изменить настройки или полностью отключить защиту. Никаких обязательств и сложных процедур — всё управляется в пару кликов из личного кабинета.'
    },
    {
      question: 'TeleSafe блокирует сообщения?',
      answer: 'Нет. TeleSafe никогда не блокирует, не удаляет и не скрывает ваши сообщения. Мы только предупреждаем вас о возможной угрозе. Все решения о том, как поступить с сообщением, принимаете только вы.'
    },
    {
      question: 'Насколько быстро приходят уведомления?',
      answer: 'Анализ происходит мгновенно — в течение 1-2 секунд после получения сообщения. Если обнаружена угроза, вы сразу получите понятное уведомление с объяснением риска и рекомендациями.'
    }
  ];

  return (
    <section id="faq" className="py-24 bg-gradient-to-b from-slate-50 to-white">
      <div className="max-w-4xl mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-4xl text-slate-900 mb-4">
            Частые вопросы
          </h2>
          <p className="text-xl text-slate-600">
            Всё, что нужно знать о TeleSafe
          </p>
        </div>

        <div className="space-y-4">
          {faqs.map((faq, index) => (
            <div 
              key={index}
              className="bg-white rounded-2xl border border-slate-200 overflow-hidden hover:shadow-lg transition-shadow"
            >
              <button
                onClick={() => setOpenIndex(openIndex === index ? null : index)}
                className="w-full px-8 py-6 flex items-center justify-between text-left"
              >
                <span className="text-lg text-slate-900 pr-8">
                  {faq.question}
                </span>
                <ChevronDown 
                  className={`w-5 h-5 text-slate-400 flex-shrink-0 transition-transform ${
                    openIndex === index ? 'rotate-180' : ''
                  }`}
                />
              </button>
              
              <div 
                className={`overflow-hidden transition-all ${
                  openIndex === index ? 'max-h-96' : 'max-h-0'
                }`}
              >
                <div className="px-8 pb-6 text-slate-600 leading-relaxed">
                  {faq.answer}
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-12 bg-cyan-50 rounded-2xl p-8 text-center">
          <p className="text-slate-700 mb-4">
            Не нашли ответ на свой вопрос?
          </p>
          <a 
            href="mailto:support@telesafe.ru" 
            className="text-cyan-600 hover:text-cyan-700 underline"
          >
            Напишите нам: support@telesafe.ru
          </a>
        </div>
      </div>
    </section>
  );
}
