#!/usr/bin/env python3
"""
Скрипт для помощи в экспорте ресурсов из Figma в Android проект.
Используйте этот скрипт после экспорта ресурсов из Figma.
"""

import json
import os
import re
from pathlib import Path

# Пути к ресурсам Android
RES_DIR = Path("app/src/main/res")
VALUES_DIR = RES_DIR / "values"
DRAWABLE_DIR = RES_DIR / "drawable"

def extract_colors_from_figma_export(colors_file):
    """Извлекает цвета из экспортированного файла Figma"""
    colors = {}
    
    if colors_file.endswith('.json'):
        with open(colors_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Обработка разных форматов экспорта Figma
            if isinstance(data, dict):
                if 'colors' in data:
                    colors = data['colors']
                elif 'tokens' in data:
                    colors = data['tokens'].get('colors', {})
    elif colors_file.endswith('.css') or colors_file.endswith('.scss'):
        # Парсинг CSS переменных
        with open(colors_file, 'r', encoding='utf-8') as f:
            content = f.read()
            pattern = r'--([\w-]+):\s*#?([\w\d]+);?'
            matches = re.findall(pattern, content)
            colors = {name: f"#{value}" if not value.startswith('#') else value 
                    for name, value in matches}
    
    return colors

def create_colors_xml(colors_dict, output_file):
    """Создает colors.xml из словаря цветов"""
    xml_content = '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    
    for name, value in colors_dict.items():
        # Конвертация имени в формат Android (lowercase, underscores)
        android_name = name.lower().replace('-', '_').replace(' ', '_')
        xml_content += f'    <color name="{android_name}">{value}</color>\n'
    
    xml_content += '</resources>\n'
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(xml_content)
    
    print(f"✅ Создан {output_file}")

def extract_dimens_from_figma(dimens_file):
    """Извлекает размеры из экспорта Figma"""
    dimens = {}
    
    if dimens_file.endswith('.json'):
        with open(dimens_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, dict):
                if 'spacing' in data:
                    dimens.update(data['spacing'])
                if 'sizing' in data:
                    dimens.update(data['sizing'])
    
    return dimens

def create_dimens_xml(dimens_dict, output_file):
    """Создает dimens.xml из словаря размеров"""
    xml_content = '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    
    for name, value in dimens_dict.items():
        android_name = name.lower().replace('-', '_').replace(' ', '_')
        # Конвертация px в dp/sp
        if isinstance(value, (int, float)):
            # Предполагаем, что значения в px, конвертируем в dp
            dp_value = f"{int(value)}dp"
        else:
            dp_value = str(value)
        
        xml_content += f'    <dimen name="{android_name}">{dp_value}</dimen>\n'
    
    xml_content += '</resources>\n'
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(xml_content)
    
    print(f"✅ Создан {output_file}")

def main():
    print("🎨 Экспорт ресурсов из Figma в Android")
    print("=" * 50)
    
    # Проверка существования директорий
    VALUES_DIR.mkdir(parents=True, exist_ok=True)
    DRAWABLE_DIR.mkdir(parents=True, exist_ok=True)
    
    print("\n📋 Инструкция:")
    print("1. Откройте файл 'Parent Control Module Design.make' в Figma")
    print("2. Экспортируйте цвета (используйте плагин Figma Tokens или вручную)")
    print("3. Экспортируйте иконки (PNG/SVG)")
    print("4. Поместите экспортированные файлы в папку 'figma_export/'")
    print("\nИли используйте интерактивный режим ниже:\n")
    
    # Интерактивный режим
    colors_file = input("Путь к файлу с цветами (JSON/CSS, Enter для пропуска): ").strip()
    if colors_file and os.path.exists(colors_file):
        colors = extract_colors_from_figma_export(colors_file)
        if colors:
            output_colors = VALUES_DIR / "colors_figma.xml"
            create_colors_xml(colors, output_colors)
            print(f"\n💡 Объедините цвета из {output_colors} с существующим colors.xml")
    
    dimens_file = input("Путь к файлу с размерами (JSON, Enter для пропуска): ").strip()
    if dimens_file and os.path.exists(dimens_file):
        dimens = extract_dimens_from_figma(dimens_file)
        if dimens:
            output_dimens = VALUES_DIR / "dimens_figma.xml"
            create_dimens_xml(dimens, output_dimens)
            print(f"\n💡 Объедините размеры из {output_dimens} с существующим dimens.xml")
    
    print("\n✅ Готово! Теперь добавьте иконки в res/drawable/")

if __name__ == "__main__":
    main()

