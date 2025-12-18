import os
from typing import Dict, Optional

try:
    from openai import OpenAI
    from dotenv import load_dotenv
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

load_dotenv()


class SimpleAIAnalyzer:
    def __init__(self, api_key=None):
        # Сначала пробуем переданный ключ, потом из env, потом из БД
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        if OPENAI_AVAILABLE and self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"AI analyzer init error: {e}")
                self.client = None
    
    def update_key(self, api_key: str):
        """Обновить API ключ"""
        self.api_key = api_key
        if OPENAI_AVAILABLE and self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"AI analyzer update error: {e}")
                self.client = None
        else:
            self.client = None

    def analyze_message(self, text: str, sender_info: Optional[Dict] = None) -> Optional[Dict]:
        """Анализ сообщения через OpenAI GPT. Возвращает score (0-100) и объяснение."""
        if not self.client or not text:
            return None

        prompt = f"""Проанализируй это сообщение из Telegram на наличие угроз:

Сообщение: "{text[:500]}"

Ответь ТОЛЬКО числом от 0 до 100, где:
0 = полностью безопасно
50 = подозрительно
100 = крайне опасно

И через запятую короткое объяснение (до 10 слов).

Примеры:
"Привет, как дела?" → "5, обычное приветствие"
"Отправь мне деньги на криптокошелёк" → "85, финансовое мошенничество"
"Ты дурак" → "40, оскорбление"

Ответ для этого сообщения:"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=50,
                temperature=0.3
            )

            result = response.choices[0].message.content.strip()
            if "," in result:
                score_str, explanation = result.split(",", 1)
                try:
                    score = int(score_str.strip())
                    return {
                        "score": min(100, max(0, score)),
                        "explanation": explanation.strip(),
                        "source": "openai"
                    }
                except ValueError:
                    return None
        except Exception as e:
            print(f"AI analysis error: {e}")
            return None

        return None


# Глобальный экземпляр
_analyzer = None


def get_analyzer(api_key=None) -> SimpleAIAnalyzer:
    """Получить глобальный экземпляр анализатора (singleton)"""
    global _analyzer
    if _analyzer is None:
        _analyzer = SimpleAIAnalyzer(api_key=api_key)
    elif api_key and api_key != _analyzer.api_key:
        _analyzer.update_key(api_key)
    return _analyzer

