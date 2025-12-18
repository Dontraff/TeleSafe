"""
Хранение сессий Telegram
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class SessionStorage:
    """
    Управление хранением сессий Telegram
    """
    
    def __init__(self, storage_dir: Optional[str] = None):
        """
        Args:
            storage_dir: Директория для хранения сессий (по умолчанию ~/.telegram_guardian)
        """
        if storage_dir:
            self.storage_dir = Path(storage_dir)
        else:
            self.storage_dir = Path.home() / ".telegram_guardian"
        
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    def save_session(self, session_data: Dict) -> str:
        """
        Сохранить сессию
        
        Args:
            session_data: {
                'session': str,      # Сессия в формате строки
                'user': dict,         # Информация о пользователе
                'platform': str,      # Платформа
                'method': str,        # Метод подключения
                'tdata_path': str     # (опционально) Путь к tdata
            }
            
        Returns:
            str: Путь к сохраненному файлу
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        user_id = session_data.get('user', {}).get('id', 'unknown')
        filename = f"session_{user_id}_{timestamp}.json"
        path = self.storage_dir / filename
        
        # Добавляем метаданные
        full_data = {
            'created_at': datetime.now().isoformat(),
            **session_data
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(full_data, f, indent=2, ensure_ascii=False)
        
        return str(path)
    
    def load_sessions(self) -> List[Dict]:
        """
        Загрузить все сохраненные сессии
        
        Returns:
            list: Список словарей с данными сессий
        """
        sessions = []
        
        for file in self.storage_dir.glob('session_*.json'):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    data['_file_path'] = str(file)
                    sessions.append(data)
            except Exception as e:
                print(f"Ошибка загрузки сессии {file}: {e}")
        
        # Сортируем по дате создания (новые первыми)
        sessions.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return sessions
    
    def get_latest_session(self, user_id: Optional[int] = None) -> Optional[Dict]:
        """
        Получить последнюю сессию (опционально для конкретного пользователя)
        
        Args:
            user_id: ID пользователя (если None, возвращает последнюю любую)
            
        Returns:
            dict: Данные сессии или None
        """
        sessions = self.load_sessions()
        
        if user_id:
            sessions = [s for s in sessions if s.get('user', {}).get('id') == user_id]
        
        return sessions[0] if sessions else None
    
    def delete_session(self, file_path: str) -> bool:
        """
        Удалить сессию
        
        Args:
            file_path: Путь к файлу сессии
            
        Returns:
            bool: True если удалено успешно
        """
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                path.unlink()
                return True
            return False
        except Exception as e:
            print(f"Ошибка удаления сессии: {e}")
            return False
    
    def get_session_string(self, session_data: Dict) -> Optional[str]:
        """
        Извлечь строку сессии из данных
        
        Args:
            session_data: Данные сессии
            
        Returns:
            str: Строка сессии или None
        """
        return session_data.get('session')
    
    def list_sessions(self) -> List[Dict]:
        """
        Получить список всех сессий с краткой информацией
        
        Returns:
            list: Список словарей с краткой информацией
        """
        sessions = self.load_sessions()
        return [
            {
                'file': s.get('_file_path', ''),
                'user': s.get('user', {}).get('first_name', 'Unknown'),
                'platform': s.get('platform', 'unknown'),
                'method': s.get('method', 'unknown'),
                'created_at': s.get('created_at', '')
            }
            for s in sessions
        ]


if __name__ == "__main__":
    storage = SessionStorage()
    
    # Пример сохранения
    test_session = {
        'session': 'test_session_string_12345',
        'user': {
            'id': 123456789,
            'first_name': 'Test',
            'username': 'testuser'
        },
        'platform': 'windows',
        'method': 'tdata'
    }
    
    path = storage.save_session(test_session)
    print(f"✅ Сессия сохранена: {path}")
    
    # Загрузка всех сессий
    sessions = storage.load_sessions()
    print(f"📁 Найдено сессий: {len(sessions)}")
    
    # Список сессий
    for s in storage.list_sessions():
        print(f"  - {s['user']} ({s['platform']}) - {s['created_at']}")

