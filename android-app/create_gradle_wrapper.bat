@echo off
REM Создание Gradle Wrapper для Windows

echo Создание Gradle Wrapper...
echo.

REM Проверяем наличие Gradle
where gradle >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ОШИБКА] Gradle не найден в PATH
    echo.
    echo Установите Gradle:
    echo 1. Скачайте с https://gradle.org/releases/
    echo 2. Распакуйте в папку (например, C:\Gradle)
    echo 3. Добавьте в PATH: C:\Gradle\gradle-8.5\bin
    echo.
    echo Или используйте Android Studio для создания wrapper
    pause
    exit /b 1
)

echo Создание wrapper с Gradle 8.5...
gradle wrapper --gradle-version=8.5 --distribution-type=bin

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo Gradle Wrapper создан успешно!
    echo ========================================
    echo.
    echo Теперь можно использовать:
    echo   gradlew.bat assembleDebug
    echo.
) else (
    echo.
    echo [ОШИБКА] Не удалось создать wrapper
    pause
    exit /b 1
)

pause

