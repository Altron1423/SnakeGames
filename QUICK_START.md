# 🍎 Система бонусов - Быстрый старт

## ⚡ За 5 минут

### 1. Импортирование классов

```python
from libs.game.entitys import Fruit, ClientFruit
from libs.math import Position2
```

### 2. Создание фрукта

```python
# Создать фрукт с бонусом роста
fruit = Fruit(bonus_type="growth")

# Проверить атрибуты
print(f"Тип бонуса: {fruit.bonus_type}")      # "growth"
print(f"Очки: {fruit.scored}")                # 100
print(f"Аниматор: {fruit.animator_name}")     # "fruit_growth"
```

### 3. Размещение на карте

```python
# На сервере
fruit.transition_to(map_block)
fruit.position = Position2(100, 150)

# Получить пластину и добавить фрукт
plate_pos, plate, height = map_block.get_info_positon(fruit.position)
plate.entities.append(fruit)
```

### 4. Синхронизация с клиентом

```python
# На сервере: отправить данные фрукта
dto = EntityToClientDTO(
    name=fruit.name,
    id=fruit.id,
    position=fruit.position,
    orientation=fruit.orientation,
    visual_action="idle"
)
```

### 5. Отрисовка на клиенте

```python
# На клиенте
client_fruit = ClientFruit("growth")
client_fruit.update_from_server(server_data)

# Получить поверхность для отрисовки
surface = client_fruit.get_surface()
screen.blit(surface, (client_fruit.position.x, client_fruit.position.y))
```

---

## 📚 Основные методы

### Fruit (Серверный класс)

```python
# Создание
fruit = Fruit(bonus_type="growth")

# Получить аниматор
animator = fruit.get_animator()
```

### ClientFruit (Клиентский класс)

```python
# Создание
client_fruit = ClientFruit(bonus_type="growth")

# Обновить из серверных данных
client_fruit.update_from_server(server_data)

# Установить масштаб
client_fruit.set_scale(camera_scale)

# Получить текущий кадр анимации
surface = client_fruit.get_surface()
```

---

## 🎮 Цикл жизни фрукта

```
1. SERVER: Создание
   fruit = Fruit("growth")
   
2. SERVER: Размещение
   fruit.transition_to(map_block)
   plate.entities.append(fruit)
   
3. SERVER: Синхронизация
   send_entity_data_to_client(fruit)
   
4. CLIENT: Получение
   client_fruit = ClientFruit()
   client_fruit.update_from_server(data)
   
5. CLIENT: Отрисовка
   surface = client_fruit.get_surface()
   render(surface, position)
   
6. GAME: Сбор
   if player.position == fruit.position:
       player.add_xp(fruit.scored)
       remove_fruit(fruit)
```

---

## 📖 Где что найти?

| Что | Где |
|-----|-----|
| Класс Fruit | `libs/game/entitys/fruit.py` |
| Класс ClientFruit | `libs/game/entitys/client_fruit.py` |
| Конфиг аниматора | `src/data/animators/entities/fruit_animator.json` |
| Текстура | `src/data/images/fruit_growth.png` |
| Полная документация | `docs/BONUS_SYSTEM.md` |
| Примеры | `docs/BONUS_SYSTEM_EXAMPLES.md` |
| Интеграция | `FRUITS_INTEGRATION.md` |

---

## ✨ Примеры

### Пример 1: Создание множества фруктов

```python
from libs.game.entitys import Fruit
import random

def spawn_fruits(map_block, count=10):
    fruits = []
    for i in range(count):
        fruit = Fruit("growth")
        fruit.name = f"fruit_{i}"
        
        x = random.randint(50, 300)
        z = random.randint(50, 300)
        
        fruit.transition_to(map_block)
        fruit.position = Position2(x, z)
        
        plate_pos, plate, _ = map_block.get_info_positon(fruit.position)
        plate.entities.append(fruit)
        
        fruits.append(fruit)
    
    return fruits
```

### Пример 2: Получение аниматора

```python
fruit = Fruit("growth")
animator = fruit.get_animator()

if animator:
    animator.set_type("idle")
    surface = animator.get_surface()
    print(f"Размер: {surface.get_size()}")
```

### Пример 3: Проверка типа фрукта

```python
fruit = Fruit("growth")

if fruit.entity_type == "Fruit":
    print(f"Это фрукт с бонусом: {fruit.bonus_type}")
    print(f"Очки: {fruit.scored}")
```

---

## 🔧 Добавление нового типа бонуса

Чтобы добавить новый тип (например "speed"):

### Шаг 1: Обновить fruit.py

```python
BonusType = Literal["growth", "speed"]  # Добавить новый тип

BONUS_TEXTURE_MAP["speed"] = "fruit_speed"
BONUS_SCORE_MAP["speed"] = 150
```

### Шаг 2: Создать текстуру

Создать файл `src/data/images/fruit_speed.png`

### Шаг 3: Создать конфиг аниматора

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

### Шаг 4: Готово!

```python
fruit = Fruit("speed")  # Теперь работает!
```

---

## 🧪 Тестирование

```bash
# Проверить синтаксис и структуру
python3 testing_fruit_syntax.py

# Полный тест (требует pygame)
python3 testing_fruit_system.py
```

---

## 📞 Поддержка

Вопросы? Смотрите:
- `docs/BONUS_SYSTEM.md` — подробная архитектура
- `docs/BONUS_SYSTEM_EXAMPLES.md` — много примеров
- `FRUITS_INTEGRATION.md` — пошаговая интеграция
