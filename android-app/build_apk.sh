#!/bin/bash
# Скрипт для сборки APK файла на Linux/Mac
# Использование: ./build_apk.sh [debug|release]

BUILD_TYPE=${1:-debug}

echo "========================================"
echo "Сборка APK файла: $BUILD_TYPE"
echo "========================================"
echo ""

# Проверяем наличие Java
if ! command -v java &> /dev/null; then
    echo "[ОШИБКА] Java не найдена в PATH"
    echo "Установите Java JDK 17 или выше"
    exit 1
fi

# Проверяем наличие Android SDK
if [ ! -f "local.properties" ]; then
    echo "[ОШИБКА] Файл local.properties не найден"
    echo "Создайте файл local.properties со следующим содержимым:"
    echo "sdk.dir=/home/username/Android/Sdk"
    echo ""
    echo "Или укажите путь к Android SDK вручную"
    exit 1
fi

# Создаем gradlew если его нет
if [ ! -f "gradlew" ]; then
    echo "Создание Gradle Wrapper..."
    gradle wrapper --gradle-version=8.5
    if [ $? -ne 0 ]; then
        echo "[ОШИБКА] Не удалось создать Gradle Wrapper"
        echo "Установите Gradle: https://gradle.org/install/"
        exit 1
    fi
    chmod +x gradlew
fi

echo "Очистка предыдущих сборок..."
./gradlew clean
if [ $? -ne 0 ]; then
    echo "[ОШИБКА] Ошибка при очистке"
    exit 1
fi

echo ""
echo "Сборка APK файла..."
if [ "$BUILD_TYPE" == "release" ]; then
    ./gradlew assembleRelease
else
    ./gradlew assembleDebug
fi

if [ $? -ne 0 ]; then
    echo "[ОШИБКА] Ошибка при сборке"
    exit 1
fi

echo ""
echo "========================================"
echo "Сборка завершена успешно!"
echo "========================================"
echo ""

# Показываем путь к APK
if [ "$BUILD_TYPE" == "release" ]; then
    APK_PATH="app/build/outputs/apk/release/app-release.apk"
    echo "APK файл: $APK_PATH"
else
    APK_PATH="app/build/outputs/apk/debug/app-debug.apk"
    echo "APK файл: $APK_PATH"
fi

if [ -f "$APK_PATH" ]; then
    echo ""
    echo "Файл готов к установке!"
    echo "Размер файла:"
    ls -lh "$APK_PATH"
else
    echo "[ОШИБКА] APK файл не найден по пути: $APK_PATH"
fi

echo ""

