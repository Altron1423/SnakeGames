# 🍎 Система Бонусов (Fruits)

Система бонусов реализована через класс `Fruit` и позволяет добавлять различные эффекты при сборе фруктов на карте.

## 📋 Структура системы

### Основные классы

#### `Fruit` (Серверная сущность)
**Файл**: `libs/game/entitys/fruit.py`

Базовый класс для фруктов на сервере. Наследует от `Item`.

**Атрибуты**:
- `bonus_type: BonusType` — тип бонуса (текущие: `"growth"`)
- `scored: int` — количество очков за сбор фрукта
- `animator_name: str` — имя аниматора для визуализации

**Методы**:
- `__init__(bonus_type: BonusType = "growth")` — инициализация фрукта с типом бонуса
- `get_animator() -> EntityAnimator | None` — получить аниматор для отрисовки

**Пример использования**:
```python
from libs.game.entitys import Fruit

# Создание фрукта с бонусом роста
fruit = Fruit(bonus_type="growth")
print(f"Бонус: {fruit.bonus_type}, Очки: {fruit.scored}")
```

#### `ClientFruit` (Клиентская сущность)
**Файл**: `libs/game/entitys/client_fruit.py`

Клиентская версия фрукта для отрисовки. Наследует от `Fruit`.

**Атрибуты**:
- `animator: EntityAnimator | None` — аниматор для отрисовки

**Методы**:
- `update_from_server(data: EntityToClientDTO)` — обновить состояние из серверных данных
- `set_scale(scale: float)` — установить масштаб визуализации
- `get_surface()` — получить текущий кадр анимации

---

## 🎨 Типы бонусов

### Таблица бонусов

| Тип | Строка | Текстура | Очки | Эффект |
|-----|--------|----------|------|--------|
| Рост | `"growth"` | `fruit_growth` | 100 | Увеличение длины змейки на 1 |

**Карты типов**:
- `BONUS_TEXTURE_MAP` — соответствие типов бонусов названиям текстур
- `BONUS_SCORE_MAP` — соответствие типов бонусов количеству очков

---

## 🎬 Система анимаций

### Конфигурация аниматора

**Файл**: `src/data/animators/entities/fruit_animator.json`

```json
{
  "type": "entity_animator",
  "data": {
    "name": "fruit_growth",
    "size": "<Size:32,32>",
    "animation_pack": {
      "idle": {
        "texture": "fruit_growth",
        "length": 1,
        "speed": 1,
        "line": 0
      }
    }
  }
}
```

**Параметры**:
- `name` — идентификатор аниматора (должен совпадать с `animator_name` в классе)
- `size` — размер одного кадра анимации (32x32 пикселя)
- `animation_pack.idle` — покойная анимация (фрукт не движется)
  - `texture` — имя файла текстуры (без расширения)
  - `length` — количество кадров в анимации
  - `speed` — скорость смены кадров (в тиках)
  - `line` — номер строки в спрайт-листе (0 = первая строка)

### Текстуры

**Путь**: `src/data/images/fruit_growth.png`

Размер: **32x32 пикселей**

---

## 🔧 Механика сбора фруктов

### Серверная сторона

В классе `Player.update()` есть логика сбора фруктов:

```python
move_result, collected_fruit = self.__move_plate__()

if move_result == 1 and collected_fruit is not None:
    self.add_xp(collected_fruit.scored)
    # Фрукт удаляется с карты
    _, fruit_plate, _ = self.__get_info_positon__(self.position)
    if collected_fruit in fruit_plate.entities:
        fruit_plate.entities.remove(collected_fruit)
```

**Процесс**:
1. Игрок движется на клетку с фруктом
2. `__move_plate__()` возвращает `move_result == 1` и объект фрукта
3. Игроку добавляются очки (XP) из `fruit.scored`
4. **Важно**: Текущая логика в `Player.update()` добавляет XP, но **применение бонуса** должно быть реализовано отдельно!

### Клиентская сторона

`ClientFruit` синхронизируется с сервером через `EntityToClientDTO` и отрисовывается через аниматор.

---

## 📝 Добавление новых типов бонусов

Чтобы добавить новый тип бонуса (например, `"speed"`):

### 1. Обновить типы в `fruit.py`

```python
BonusType = Literal["growth", "speed"]  # Добавить новый тип

BONUS_TEXTURE_MAP: dict[BonusType, str] = {
    "growth": "fruit_growth",
    "speed": "fruit_speed",  # Новая текстура
}

BONUS_SCORE_MAP: dict[BonusType, int] = {
    "growth": 100,
    "speed": 150,  # Новое количество очков
}
```

### 2. Создать новую текстуру

Создать файл `src/data/images/fruit_speed.png` (размер: 32x32)

### 3. Создать конфигурацию аниматора

Добавить в `src/data/animators/entities/fruit_animator.json`:

```json
{
  "type": "entity_animator",
  "data": {
    "name": "fruit_speed",
    "size": "<Size:32,32>",
    "animation_pack": {
      "idle": {
        "texture": "fruit_speed",
        "length": 1,
        "speed": 1,
        "line": 0
      }
    }
  }
}
```

### 4. Реализовать применение бонуса

В классе `Player` или `GameServer` добавить обработку новых типов бонусов.

---

## 🎯 TODO: Реализация применения бонусов

Текущая система настроена на **структуру и организацию**, но **применение бонусов** требует реализации:

- [ ] **Обработка бонуса "growth"** — увеличение длины змейки на 1
- [ ] Система уведомлений игроку о собранном фрукте
- [ ] Звуковые эффекты при сборе
- [ ] Анимация эффекта при сборе
- [ ] Поддержка новых типов бонусов

**Механика роста**: На текущий момент логика уже добавляет XP, но нужно добавить механику:
- Увеличить длину тела змейки на 1 сегмент
- Или применить XP-ориентированный прогресс (зависит от того как реализована система уровней)

---

## 🧪 Тестирование

```python
# Создание фрукта
fruit = Fruit("growth")
print(f"Тип: {fruit.bonus_type}")  # growth
print(f"Очки: {fruit.scored}")     # 100
print(f"Аниматор: {fruit.animator_name}")  # fruit_growth

# Получение аниматора
animator = fruit.get_animator()
if animator:
    print(f"Аниматор загружен: {animator}")
    animator.set_type("idle")
    surface = animator.get_surface()
```

---

## 📚 Связанные файлы

- `libs/game/entitys/fruit.py` — основной класс фрукта
- `libs/game/entitys/client_fruit.py` — клиентская версия
- `libs/game/entitys/entity.py` — базовый класс сущностей
- `libs/game/entitys/item.py` — базовый класс предметов
- `src/data/animators/entities/fruit_animator.json` — конфигурация аниматора
- `src/data/images/fruit_growth.png` — текстура для бонуса роста
