import json
import os
from datetime import datetime
from typing import Dict, Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

try:
    from openai import OpenAI

    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class SimpleAIAnalyzer:

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        if OPENAI_AVAILABLE and self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"AI analyzer init error: {e}")
                self.client = None

    def update_key(self, api_key: str) -> None:
        self.api_key = api_key
        if OPENAI_AVAILABLE and self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"AI analyzer update error: {e}")
                self.client = None
        else:
            self.client = None

    def analyze_interaction(self, payload: Dict) -> Optional[Dict]:
        if not self.client:
            return None

        text = (payload.get("last_message_text") or "").strip()
        file_name = (payload.get("last_file") or "").strip()
        country = (payload.get("country") or "").strip()
        phone = (payload.get("phone") or "").strip()
        chat_title = (payload.get("chat_title") or "").strip()
        is_group = bool(payload.get("is_group", False))

        # numeric/bool-ish metadata
        account_age_days = payload.get("account_age_days")
        common_chats = payload.get("common_chats")
        is_mutual = payload.get("is_mutual_contact")
        repeat_broadcast = bool(payload.get("repeat_broadcast", False))
        adds_without_consent = bool(payload.get("adds_without_consent", False))
        first_message_ad = bool(payload.get("first_message_ad", False))
        leaves_after_post = bool(payload.get("leaves_after_post", False))

        # Time normalization (best-effort)
        message_time = payload.get("last_message_time")
        hour = None
        time_str = ""
        try:
            if isinstance(message_time, datetime):
                dt = message_time
            elif message_time:
                dt = datetime.fromisoformat(str(message_time))
            else:
                dt = None
            if dt:
                hour = dt.hour
                time_str = dt.isoformat(sep=" ", timespec="seconds")
        except Exception:
            time_str = str(message_time) if message_time else ""

        prompt = f"""Ты — эксперт по информационной безопасности и социальной инженерии. Оцени риск для ребёнка (10–16 лет) в Telegram.

ДАННЫЕ:
- Текст: {json.dumps(text[:1500] if text else "", ensure_ascii=False)}
- Файл (имя): {json.dumps(file_name, ensure_ascii=False)}
- Чат: {json.dumps(chat_title, ensure_ascii=False)}
- Группа: {str(is_group)}
- Время сообщения: {json.dumps(time_str, ensure_ascii=False)} (час: {hour})
- Страна (если известна): {json.dumps(country, ensure_ascii=False)}
- Телефон (если известен): {json.dumps(phone, ensure_ascii=False)}
- Возраст аккаунта (дней): {account_age_days}
- Общих чатов: {common_chats}
- Взаимный контакт: {is_mutual}
- Поведение: repeat_broadcast={repeat_broadcast}, adds_without_consent={adds_without_consent}, first_message_ad={first_message_ad}, leaves_after_post={leaves_after_post}

ЗАДАЧА:
1) Проанализируй социальную инженерию: просьбы денег/крипты, давление, срочность, "секрет", выманивание данных/фото, "работа/лёгкие деньги", встречи.
2) Проанализируй файлы: опасные расширения, фишинг-документы, подозрительные архивы, намёки на стиллер/майнер.
3) Учти метаданные как контекст риска.

Ответь строго JSON-объектом:
{{
  "score": 0..100,
  "severity": "low|medium|high|critical",
  "threat_type": "safe|fraud|grooming|bullying|aggression|phishing|malware|inappropriate|suspicious",
  "explanation": "2-3 предложения по сути",
  "risk_factors": ["короткие пункты факторов риска"],
  "recommendation": "краткое действие для родителя"
}}
"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=450,
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            result = response.choices[0].message.content.strip()
            analysis = json.loads(result)

            score = int(analysis.get("score", 0))
            score = min(100, max(0, score))

            return {
                "score": score,
                "severity": analysis.get("severity", "medium"),
                "threat_type": analysis.get("threat_type", "suspicious"),
                "explanation": analysis.get("explanation", ""),
                "risk_factors": analysis.get("risk_factors", []) or [],
                "recommendation": analysis.get("recommendation", ""),
                "source": "openai",
            }
        except Exception as e:
            print(f"AI analysis error: {e}")
            return None

    # Backward-compat: leave old signature used by some older code
    def analyze_message(self, text: str, sender_info: Optional[Dict] = None) -> Optional[Dict]:
        payload = dict(sender_info or {})
        payload["last_message_text"] = text
        return self.analyze_interaction(payload)


_analyzer = None


def get_analyzer(api_key=None) -> SimpleAIAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = SimpleAIAnalyzer(api_key=api_key)
    elif api_key and api_key != _analyzer.api_key:
        _analyzer.update_key(api_key)
    return _analyzer

