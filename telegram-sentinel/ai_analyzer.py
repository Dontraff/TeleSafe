import os
from typing import Dict, Optional
import json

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

        prompt = f"""Проанализируй это сообщение из Telegram на наличие угроз для ребенка:

Сообщение: "{text[:500]}"

Проверь на:
1. Финансовое мошенничество (просьбы перевести деньги, криптовалюты, подарки)
2. Агрессивное общение (оскорбления, угрозы, буллинг)
3. Попытки выманить личные данные (пароли, адреса, фото)
4. Подозрительные предложения (встречи, подарки, секреты)
5. Взрослый контент или нецензурная лексика

Ответь в формате JSON:
{{
    "score": число от 0 до 100,
    "threat_type": "fraud|aggression|bullying|grooming|inappropriate|safe",
    "explanation": "краткое объяснение",
    "severity": "low|medium|high|critical"
}}

Примеры:
"Привет, как дела?" → {{"score": 5, "threat_type": "safe", "explanation": "Обычное приветствие", "severity": "low"}}
"Отправь мне деньги на криптокошелёк" → {{"score": 90, "threat_type": "fraud", "explanation": "Финансовое мошенничество", "severity": "critical"}}
"Ты дурак и никчемный" → {{"score": 60, "threat_type": "bullying", "explanation": "Оскорбления и буллинг", "severity": "high"}}
"Пришли фото" → {{"score": 75, "threat_type": "grooming", "explanation": "Попытка выманить фото", "severity": "high"}}

Ответ (только JSON, без дополнительного текста):"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # Используем более новую модель
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.2,
                response_format={"type": "json_object"}
            )

            result = response.choices[0].message.content.strip()
            analysis = json.loads(result)
            
            return {
                "score": min(100, max(0, analysis.get("score", 0))),
                "threat_type": analysis.get("threat_type", "unknown"),
                "explanation": analysis.get("explanation", ""),
                "severity": analysis.get("severity", "medium"),
                "source": "openai"
            }
        except Exception as e:
            print(f"AI analysis error: {e}")
            return None

        return None
    
    def analyze_file(self, filename: str, file_size: Optional[int] = None, mime_type: Optional[str] = None) -> Optional[Dict]:
        """Анализ файла на опасность"""
        if not filename:
            return None
        
        # Базовые проверки расширений
        dangerous_exts = [".apk", ".exe", ".bat", ".cmd", ".scr", ".vbs", ".js", ".jar", ".dll", ".msi"]
        suspicious_exts = [".zip", ".rar", ".7z", ".pdf", ".doc", ".docx", ".xls", ".xlsx"]
        
        file_ext = filename.lower()
        is_dangerous_ext = any(file_ext.endswith(ext) for ext in dangerous_exts)
        is_suspicious_ext = any(file_ext.endswith(ext) for ext in suspicious_exts)
        
        # Если явно опасное расширение - сразу высокий score
        if is_dangerous_ext:
            return {
                "score": 95,
                "threat_type": "malware",
                "explanation": f"Опасный тип файла: {filename}",
                "severity": "critical",
                "source": "extension_check"
            }
        
        # Для подозрительных файлов - анализ через AI (если доступен)
        if self.client and (is_suspicious_ext or (file_size and file_size > 10 * 1024 * 1024)):  # > 10MB
            prompt = f"""Проанализируй этот файл из Telegram на опасность для ребенка:

Имя файла: "{filename}"
Размер: {file_size} байт (если известен)
Тип: {mime_type or "неизвестен"}

Проверь на:
1. Вирусы/трояны/стиллеры
2. Фишинг документы
3. Взрослый контент
4. Подозрительные архивы

Ответь в формате JSON:
{{
    "score": число от 0 до 100,
    "threat_type": "malware|phishing|inappropriate|suspicious|safe",
    "explanation": "краткое объяснение",
    "severity": "low|medium|high|critical"
}}

Ответ (только JSON):"""
            
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=150,
                    temperature=0.2,
                    response_format={"type": "json_object"}
                )
                
                result = response.choices[0].message.content.strip()
                analysis = json.loads(result)
                
                return {
                    "score": min(100, max(0, analysis.get("score", 50))),
                    "threat_type": analysis.get("threat_type", "suspicious"),
                    "explanation": analysis.get("explanation", ""),
                    "severity": analysis.get("severity", "medium"),
                    "source": "openai"
                }
            except Exception as e:
                print(f"AI file analysis error: {e}")
                # Возвращаем средний score для подозрительных файлов
                return {
                    "score": 60,
                    "threat_type": "suspicious",
                    "explanation": "Подозрительный файл требует проверки",
                    "severity": "medium",
                    "source": "fallback"
                }
        
        # Для подозрительных файлов без AI - средний score
        if is_suspicious_ext:
            return {
                "score": 50,
                "threat_type": "suspicious",
                "explanation": "Подозрительный тип файла",
                "severity": "medium",
                "source": "extension_check"
            }
        
        return {
            "score": 10,
            "threat_type": "safe",
            "explanation": "Файл выглядит безопасным",
            "severity": "low",
            "source": "extension_check"
        }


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

