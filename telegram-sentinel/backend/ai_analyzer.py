import json
import os
from datetime import datetime
from typing import Dict, Optional
import re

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


# -----------------------------
# MVP: анализ "текста с экрана" под социальную инженерию (Android Accessibility)
# -----------------------------

_SOCENG_PATTERNS = [
    # коды/доступ
    r"\bкод(?: из| из смс| подтверждения)?\b",
    r"\bсмс[- ]?код\b",
    r"\bодноразов(ый|ого) код\b",
    r"\bпарол(ь|я)\b",
    r"\bpin\b",
    r"\bcvv\b",
    r"\bподтверд(и|ите|ить)\b.*\b(вход|операци|перевод)\b",
    # деньги/переводы
    r"\bсрочно\b.*\b(перевед|скинь|кинь)\b",
    r"\bперевед(и|ите|ть)\b.*\b(на карту|по номеру|по телефону)\b",
    r"\b(номер карты|карта)\b",
    r"\b(счет|счёт)\b",
    r"\bкомисси(я|и)\b",
    # "я из банка/службы"
    r"\b(служба безопасности|сб банка|безопасност[ьи])\b",
    r"\b(я из банка|сотрудник банка|поддержка банка)\b",
    r"\bполици(я|и)\b",
    r"\bфсб\b",
    # семейная срочность/шантаж
    r"\b(мама|папа|сын|дочка)\b.*\b(авари(я|и)|больниц(а|е)|задержал(и|а)|попал(а|и))\b",
    r"\bне говори никому\b",
    # удалённый доступ
    r"\b(anydesk|teamviewer|удал[её]нн(ый|ого) доступ)\b",
]


def _normalize_text(text: str) -> str:
    t = (text or "").lower()
    t = t.replace("ё", "е")
    # схлопываем пробелы/переносы
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _rule_based_soceng(text: str) -> Dict:
    t = _normalize_text(text)
    score = 0.0
    signals = []
    debug = {"normalized_preview": t[:200]}

    # 4-8 цифр (часто коды)
    has_code_digits = bool(re.search(r"\d{4,8}", t))
    debug["has_code_digits"] = has_code_digits
    debug["has_word_kod"] = ("код" in t)
    debug["has_word_sms"] = ("смс" in t)
    if has_code_digits and ("код" in t or "парол" in t or "смс" in t):
        score += 0.55
        signals.append("похоже на код/пароль (4-8 цифр)")

    # номера карт (16 цифр)
    has_card = bool(re.search(r"(?:\d{4}[ -]?){3}\d{4}", t))
    debug["has_card"] = has_card
    if has_card:
        score += 0.35
        signals.append("похоже на номер карты (16 цифр)")

    # триггерные паттерны
    hits = []
    for p in _SOCENG_PATTERNS:
        if re.search(p, t):
            hits.append(p)
    debug["hit_count"] = len(hits)
    if hits:
        score += min(0.6, 0.15 * len(hits))
        signals.append(f"триггеры: {len(hits)}")

    score = float(min(score, 1.0))
    return {"score": score, "signals": signals, "hits": hits, "debug": debug}


def analyze_screen_text(text: str) -> Dict:
    """
    Возвращает:
      - risk_score: 0..1
      - category: строка
      - reason: короткая причина
      - raw: опционально (если AI)
    """
    rb_info = _rule_based_soceng(text)
    rb = float(rb_info["score"])

    # Пытаемся подключить OpenAI если ключ есть (тот же клиент/логика)
    api_key = os.getenv("OPENAI_API_KEY")
    analyzer = None
    if api_key and OPENAI_AVAILABLE:
        try:
            analyzer = get_analyzer(api_key=api_key)
        except Exception:
            analyzer = None

    if analyzer and getattr(analyzer, "client", None):
        # короткий промпт-классификатор именно под социнженерию
        prompt = f"""Ты — классификатор мошенничества и социальной инженерии в чатах/приложениях на русском.
Тебе дан текст (вырезка экрана). Определи риск, что это попытка украсть деньги/доступ (коды, пароли, переводы).
Верни ТОЛЬКО JSON:
{{
  "risk_score": число 0..1,
  "category": "normal|social_engineering|bank_fraud|tech_support_scam|urgent_family_scam",
  "reason": "коротко по-русски"
}}
Текст: {json.dumps(text[:2000], ensure_ascii=False)}"""
        try:
            response = analyzer.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            parsed = json.loads(response.choices[0].message.content.strip())
            ml = float(parsed.get("risk_score", 0.0))
            ml = max(0.0, min(1.0, ml))
            # гибрид: rule-based как "страховка"
            final_score = max(rb, 0.7 * ml + 0.3 * rb)
            return {
                "risk_score": float(final_score),
                "category": parsed.get("category", "social_engineering" if final_score >= 0.6 else "normal"),
                "reason": parsed.get("reason", "ai"),
                "raw": {"ml": parsed, "rb": rb_info},
            }
        except Exception as e:
            # fallback
            return {
                "risk_score": rb,
                "category": "social_engineering" if rb >= 0.6 else "normal",
                "reason": f"rule_based_fallback (ai_error: {e.__class__.__name__})",
                "raw": {"rb": rb_info},
            }

    # только rule-based
    return {
        "risk_score": rb,
        "category": "social_engineering" if rb >= 0.6 else "normal",
        "reason": "rule_based",
        "raw": {"rb": rb_info},
    }

