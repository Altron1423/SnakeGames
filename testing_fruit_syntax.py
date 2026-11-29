#!/usr/bin/env python3
"""
Простой тест синтаксиса классов Fruit и ClientFruit.
Не требует установки pygame.
"""

import ast
import sys
from pathlib import Path


def check_file_syntax(filepath: Path):
    """Проверить синтаксис Python файла."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        return True, "OK"
    except SyntaxError as e:
        return False, str(e)


def check_class_structure(filepath: Path, class_name: str):
    """Проверить наличие класса и его методов."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        tree = ast.parse(code)

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                methods = [m.name for m in node.body if isinstance(m, ast.FunctionDef)]
                return True, methods
        return False, f"Класс {class_name} не найден"
    except Exception as e:
        return False, str(e)


def main():
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "🍎 ПРОВЕРКА СИНТАКСИСА СИСТЕМЫ БОНУСОВ".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "=" * 58 + "╝")
    print()

    project_root = Path(__file__).parent

    files_to_check = [
        ("libs/game/entitys/fruit.py", "Fruit"),
        ("libs/game/entitys/client_fruit.py", "ClientFruit"),
    ]

    print("=" * 60)
    print("📁 Проверка файлов")
    print("=" * 60)

    all_ok = True
    for filepath_str, class_name in files_to_check:
        filepath = project_root / filepath_str
        print(f"\n✓ {filepath_str}")

        # Проверить синтаксис
        ok, msg = check_file_syntax(filepath)
        if ok:
            print(f"  ✓ Синтаксис: OK")
        else:
            print(f"  ✗ Синтаксис: ERROR")
            print(f"    {msg}")
            all_ok = False
            continue

        # Проверить класс
        ok, result = check_class_structure(filepath, class_name)
        if ok:
            methods = result
            print(f"  ✓ Класс '{class_name}': найден")
            print(f"    Методы: {', '.join(methods)}")
        else:
            print(f"  ✗ Класс '{class_name}': {result}")
            all_ok = False

    print()
    print("=" * 60)
    print("📋 Проверка конфигураций")
    print("=" * 60)

    config_files = [
        "src/data/animators/entities/fruit_animator.json",
    ]

    for config_file in config_files:
        filepath = project_root / config_file
        if filepath.exists():
            print(f"\n✓ {config_file}")
            print(f"  Размер: {filepath.stat().st_size} байт")
        else:
            print(f"\n✗ {config_file}")
            print(f"  ❌ Файл не найден!")
            all_ok = False

    print()
    print("=" * 60)
    print("🎨 Проверка текстур")
    print("=" * 60)

    texture_files = [
        "src/data/images/fruit_growth.png",
    ]

    for texture_file in texture_files:
        filepath = project_root / texture_file
        if filepath.exists():
            print(f"\n✓ {texture_file}")
            print(f"  Размер: {filepath.stat().st_size} байт")
        else:
            print(f"\n✗ {texture_file}")
            print(f"  ❌ Файл не найден!")
            all_ok = False

    print()
    print("=" * 60)
    print("📚 Проверка документации")
    print("=" * 60)

    docs = [
        "docs/BONUS_SYSTEM.md",
        "docs/BONUS_SYSTEM_EXAMPLES.md",
    ]

    for doc_file in docs:
        filepath = project_root / doc_file
        if filepath.exists():
            size = filepath.stat().st_size
            lines = len(filepath.read_text().splitlines())
            print(f"\n✓ {doc_file}")
            print(f"  Размер: {size} байт, {lines} строк")
        else:
            print(f"\n✗ {doc_file}")
            print(f"  ❌ Файл не найден!")
            all_ok = False

    print()
    print("=" * 60)
    if all_ok:
        print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО")
    else:
        print("⚠ НЕКОТОРЫЕ ПРОВЕРКИ НЕ ПРОЙДЕНЫ")
    print("=" * 60)
    print()

    if all_ok:
        print("📖 Дополнительная информация:")
        print("  - Система бонусов готова к использованию")
        print("  - Текущий тип бонуса: 'growth' (увеличение длины)")
        print("  - Для добавления новых типов см. docs/BONUS_SYSTEM.md")
        print("  - Примеры использования: docs/BONUS_SYSTEM_EXAMPLES.md")
        print()

    return 0 if all_ok else 1


if __name__ == "__main__":
    exit(main())
