#!/usr/bin/env python3
"""
Скрипт для удаления ссылок на мини-апп и ngrok из проекта
"""
import re
from pathlib import Path

root = Path(__file__).parent

files_to_update = [
    root / "config.py",
    root / "telegram-bot" / "config.py",
    root / "telegram-bot" / "bot.py",
    root / "forwarder" / "config.py",
]

def remove_miniapp_references(file_path: Path):
    """Удаляет ссылки на мини-апп и ngrok из файла"""
    if not file_path.exists():
        print(f"⚠️  Файл не найден: {file_path}")
        return False
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Удаляем ngrok URL
        content = re.sub(r'NGROK_URL\s*=\s*["\'][^"\']+["\']', 'NGROK_URL = ""', content)
        
        # Удаляем MINI_APP_URL или устанавливаем пустую строку
        content = re.sub(r'MINI_APP_URL\s*=\s*[^\n]+', 'MINI_APP_URL = ""', content)
        
        # Удаляем BACKEND_API если он ссылается на ngrok
        content = re.sub(r'BACKEND_API\s*=\s*MINI_APP_URL', 'BACKEND_API = "http://localhost:8020"', content)
        content = re.sub(r'BACKEND_API\s*=\s*["\']https://[^"\']+ngrok[^"\']+["\']', 
                        'BACKEND_API = "http://localhost:8020"', content)
        
        # Удаляем комментарии про мини-апп
        content = re.sub(r'#.*[Mm]ini.*[Aa]pp.*\n', '', content)
        content = re.sub(r'#.*[Nn]grok.*\n', '', content)
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Обновлен: {file_path}")
            return True
        else:
            print(f"⏭️  Без изменений: {file_path}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка при обработке {file_path}: {e}")
        return False

def update_bot_py(file_path: Path):
    """Специальная обработка для bot.py - убираем кнопку Mini App"""
    if not file_path.exists():
        return False
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Удаляем импорт MINI_APP_URL
        content = re.sub(r'from config import.*MINI_APP_URL[,\s]*', 
                        lambda m: m.group(0).replace('MINI_APP_URL,', '').replace(', MINI_APP_URL', ''), 
                        content)
        
        # Удаляем кнопку Mini App
        content = re.sub(r'\[InlineKeyboardButton\([^)]*[Mm]ini[^)]*\)\][,\s]*', '', content)
        content = re.sub(r'web_app=WebAppInfo\(url=MINI_APP_URL\)[,\s]*', '', content)
        
        # Удаляем условия с MINI_APP_URL
        content = re.sub(r'if\s+MINI_APP_URL[^\n]+\n', '', content)
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Обновлен bot.py: {file_path}")
            return True
        else:
            print(f"⏭️  bot.py без изменений: {file_path}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка при обработке bot.py {file_path}: {e}")
        return False

def main():
    print("=" * 60)
    print("🗑️  Удаление ссылок на мини-апп и ngrok")
    print("=" * 60)
    
    updated_count = 0
    
    for file_path in files_to_update:
        if file_path.name == "bot.py":
            if update_bot_py(file_path):
                updated_count += 1
        else:
            if remove_miniapp_references(file_path):
                updated_count += 1
    
    print("=" * 60)
    print(f"✅ Обработано файлов: {len(files_to_update)}")
    print(f"✅ Обновлено файлов: {updated_count}")
    print("=" * 60)
    print("\n📝 Рекомендации:")
    print("1. Проверьте файлы вручную")
    print("2. Убедитесь, что BACKEND_API указывает на правильный URL")
    print("3. Удалите папку mini-app если она больше не нужна")

if __name__ == "__main__":
    main()

