# 🔧 Исправление проблемы "Python не найден"

## Проблема

При запуске `start.bat` появляется ошибка:
```
❌ Python не найден! Установите Python 3.8+
```

## Решения

### Вариант 1: Использовать Python Launcher (рекомендуется)

На Windows обычно работает команда `py`:

```batch
py launch.py
```

### Вариант 2: Запустить напрямую

Если Python установлен, но не в PATH:

```batch
python launch.py
```

или

```batch
python3 launch.py
```

### Вариант 3: Использовать полный путь

Найдите где установлен Python и используйте полный путь:

```batch
C:\Python314\python.exe launch.py
```

или

```batch
C:\Users\<ваше_имя>\AppData\Local\Programs\Python\Python314\python.exe launch.py
```

### Вариант 4: Добавить Python в PATH

1. Найдите где установлен Python (обычно `C:\Python314\` или `C:\Users\<имя>\AppData\Local\Programs\Python\`)
2. Откройте "Переменные среды" (System Properties → Environment Variables)
3. В "Системные переменные" найдите `Path`
4. Добавьте путь к Python (например, `C:\Python314\`)
5. Добавьте путь к Scripts (например, `C:\Python314\Scripts\`)
6. Перезапустите командную строку

### Вариант 5: Переустановить Python

1. Скачайте Python с https://www.python.org/downloads/
2. При установке **обязательно** отметьте "Add Python to PATH"
3. Установите
4. Перезапустите командную строку

## Проверка

Проверьте что Python работает:

```batch
py --version
```

или

```batch
python --version
```

Должно показать версию (например, `Python 3.14.2`)

## Быстрый запуск без start.bat

Если `start.bat` не работает, запустите напрямую:

```batch
cd "C:\проект род контроль\telegram-sentinel"
py launch.py
```

или

```batch
cd "C:\проект род контроль\telegram-sentinel"
python launch.py
```

