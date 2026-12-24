@echo off
setlocal
cd /d "%~dp0"

echo === SnakeGames ===
echo.

if not exist ".venv\Scripts\activate.bat" (
    echo Виртуальное окружение не найдено. Создаю .venv...

    if not exist "requirements.txt" (
        echo ОШИБКА: рядом с BAT-файлом не найден requirements.txt
        pause
        exit /b 1
    )

    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -m venv .venv
    ) else (
        where python >nul 2>nul
        if errorlevel 1 (
            echo ОШИБКА: Python не найден. Установите Python 3 и добавьте его в PATH.
            pause
            exit /b 1
        )
        python -m venv .venv
    )

    if errorlevel 1 (
        echo ОШИБКА: не удалось создать виртуальное окружение.
        pause
        exit /b 1
    )

    echo.
    echo Устанавливаю зависимости из requirements.txt...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ОШИБКА: не удалось установить зависимости.
        pause
        exit /b 1
    )
) else (
    echo Найдено виртуальное окружение .venv.
)

echo.
echo Активирую виртуальное окружение...
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo ОШИБКА: не удалось активировать .venv.
    pause
    exit /b 1
)

echo Запускаю SnakeGames...
python "SNAIK_START.py"
if errorlevel 1 (
    echo.
    echo Приложение завершилось с ошибкой.
    pause
)
