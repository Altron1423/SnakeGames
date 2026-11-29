#!/usr/bin/env python3
"""
Тестовый скрипт для проверки системы бонусов (фруктов).

Проверяет:
- Создание фруктов с разными типами бонусов
- Загрузку аниматоров
- Атрибуты фруктов
"""

import sys
from pathlib import Path

# Добавить проект в путь
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from libs.game.entitys import Fruit, ClientFruit
from libs.loaders import entity_animator_loader


def test_fruit_creation():
    """Тестирование создания фруктов."""
    print("=" * 60)
    print("🧪 Тест 1: Создание фруктов")
    print("=" * 60)

    # Создать фрукт со значением по умолчанию
    fruit1 = Fruit()
    print(f"✓ Фрукт создан (по умолчанию)")
    print(f"  - Тип сущности: {fruit1.entity_type}")
    print(f"  - Тип бонуса: {fruit1.bonus_type}")
    print(f"  - Очки: {fruit1.scored}")
    print(f"  - Имя аниматора: {fruit1.animator_name}")
    print()

    # Создать фрукт с явным типом
    fruit2 = Fruit(bonus_type="growth")
    print(f"✓ Фрукт создан (growth)")
    print(f"  - Тип сущности: {fruit2.entity_type}")
    print(f"  - Тип бонуса: {fruit2.bonus_type}")
    print(f"  - Очки: {fruit2.scored}")
    print()


def test_fruit_attributes():
    """Тестирование атрибутов фруктов."""
    print("=" * 60)
    print("🧪 Тест 2: Атрибуты фруктов")
    print("=" * 60)

    fruit = Fruit("growth")
    print(f"✓ Проверка атрибутов фрукта:")
    print(f"  - ID: {fruit.id}")
    print(f"  - Имя: {fruit.name}")
    print(f"  - Позиция: {fruit.position}")
    print(f"  - Ориентация: {fruit.orientation}")
    print(f"  - Тип сущности: {fruit.entity_type}")
    print(f"  - Наследуется от Item: {hasattr(fruit, 'entity_type')}")
    print()


def test_animator_loading():
    """Тестирование загрузки аниматора."""
    print("=" * 60)
    print("🧪 Тест 3: Загрузка аниматора")
    print("=" * 60)

    fruit = Fruit("growth")
    animator = fruit.get_animator()

    if animator is not None:
        print(f"✓ Аниматор загружен успешно")
        print(f"  - Имя: {fruit.animator_name}")
        print(f"  - Размер по умолчанию: {animator.default_size}")
        print()
    else:
        print(f"⚠ Аниматор не загружен")
        print(f"  Проверьте файлы:")
        print(f"    - src/data/animators/entities/fruit_animator.json")
        print(f"    - src/data/images/fruit_growth.png")
        print()


def test_client_fruit():
    """Тестирование клиентского фрукта."""
    print("=" * 60)
    print("🧪 Тест 4: Клиентский фрукт")
    print("=" * 60)

    client_fruit = ClientFruit("growth")
    print(f"✓ ClientFruit создан")
    print(f"  - Тип сущности: {client_fruit.entity_type}")
    print(f"  - Тип бонуса: {client_fruit.bonus_type}")
    print(f"  - Аниматор загружен: {client_fruit.animator is not None}")

    if client_fruit.animator:
        client_fruit.animator.set_type("idle")
        surface = client_fruit.get_surface()
        if surface:
            print(f"✓ Поверхность получена")
            print(f"  - Размер: {surface.get_size()}")
        else:
            print(f"⚠ Поверхность не получена")
    print()


def test_fruit_comparison():
    """Сравнение разных типов фруктов."""
    print("=" * 60)
    print("🧪 Тест 5: Таблица всех типов фруктов")
    print("=" * 60)

    types = ["growth"]
    print(f"{'Тип':<15} {'Очки':<10} {'Текстура':<20}")
    print("-" * 45)

    for bonus_type in types:
        fruit = Fruit(bonus_type)
        print(f"{bonus_type:<15} {fruit.scored:<10} {fruit.animator_name:<20}")
    print()


def main():
    """Главная функция для запуска всех тестов."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "🍎 ТЕСТИРОВАНИЕ СИСТЕМЫ БОНУСОВ (ФРУКТОВ)".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "=" * 58 + "╝")
    print()

    try:
        test_fruit_creation()
        test_fruit_attributes()
        test_animator_loading()
        test_client_fruit()
        test_fruit_comparison()

        print("=" * 60)
        print("✅ Все тесты завершены")
        print("=" * 60)
        print()
        print("📚 Документация:")
        print("  - docs/BONUS_SYSTEM.md — основная документация")
        print("  - docs/BONUS_SYSTEM_EXAMPLES.md — примеры использования")
        print()

    except Exception as e:
        print()
        print("=" * 60)
        print("❌ ОШИБКА ПРИ ТЕСТИРОВАНИИ")
        print("=" * 60)
        print(f"Тип ошибки: {type(e).__name__}")
        print(f"Сообщение: {e}")
        print()
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
