@echo off
REM Скрипт для сборки APK файла на Windows
REM Использование: build_apk.bat [debug|release]

set BUILD_TYPE=%1
if "%BUILD_TYPE%"=="" set BUILD_TYPE=debug

echo ========================================
echo Сборка APK файла: %BUILD_TYPE%
echo ========================================
echo.

REM Проверяем наличие Java
where java >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ОШИБКА] Java не найдена в PATH
    echo Установите Java JDK 17 или выше
    pause
    exit /b 1
)

REM Проверяем наличие Android SDK
if not exist "local.properties" (
    echo [ОШИБКА] Файл local.properties не найден
    echo Создайте файл local.properties со следующим содержимым:
    echo sdk.dir=C:\\Users\\ВашеИмя\\AppData\\Local\\Android\\Sdk
    echo.
    echo Или укажите путь к Android SDK вручную
    pause
    exit /b 1
)

REM Создаем gradlew.bat если его нет
if not exist "gradlew.bat" (
    echo Создание Gradle Wrapper...
    call gradle wrapper --gradle-version=8.5
    if %ERRORLEVEL% NEQ 0 (
        echo [ОШИБКА] Не удалось создать Gradle Wrapper
        echo Установите Gradle: https://gradle.org/install/
        pause
        exit /b 1
    )
)

echo Очистка предыдущих сборок...
call gradlew.bat clean
if %ERRORLEVEL% NEQ 0 (
    echo [ОШИБКА] Ошибка при очистке
    pause
    exit /b 1
)

echo.
echo Сборка APK файла...
if "%BUILD_TYPE%"=="release" (
    call gradlew.bat assembleRelease
) else (
    call gradlew.bat assembleDebug
)

if %ERRORLEVEL% NEQ 0 (
    echo [ОШИБКА] Ошибка при сборке
    pause
    exit /b 1
)

echo.
echo ========================================
echo Сборка завершена успешно!
echo ========================================
echo.

REM Показываем путь к APK
if "%BUILD_TYPE%"=="release" (
    set APK_PATH=app\build\outputs\apk\release\app-release.apk
    echo APK файл: %APK_PATH%
) else (
    set APK_PATH=app\build\outputs\apk\debug\app-debug.apk
    echo APK файл: %APK_PATH%
)

if exist "%APK_PATH%" (
    echo.
    echo Файл готов к установке!
    echo Размер файла:
    dir "%APK_PATH%" | findstr /C:"app"
) else (
    echo [ОШИБКА] APK файл не найден по пути: %APK_PATH%
)

echo.
pause

