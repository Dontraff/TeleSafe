#!/bin/bash
# Создание Gradle Wrapper для Linux/Mac

echo "Создание Gradle Wrapper..."
echo ""

# Проверяем наличие Gradle
if ! command -v gradle &> /dev/null; then
    echo "[ОШИБКА] Gradle не найден в PATH"
    echo ""
    echo "Установите Gradle:"
    echo "1. Скачайте с https://gradle.org/releases/"
    echo "2. Распакуйте и добавьте в PATH"
    echo ""
    echo "Или используйте Android Studio для создания wrapper"
    exit 1
fi

echo "Создание wrapper с Gradle 8.5..."
gradle wrapper --gradle-version=8.5 --distribution-type=bin

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "Gradle Wrapper создан успешно!"
    echo "========================================"
    echo ""
    echo "Теперь можно использовать:"
    echo "  ./gradlew assembleDebug"
    echo ""
    chmod +x gradlew
else
    echo ""
    echo "[ОШИБКА] Не удалось создать wrapper"
    exit 1
fi

