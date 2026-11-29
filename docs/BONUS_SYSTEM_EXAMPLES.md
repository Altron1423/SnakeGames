# 🍎 Примеры использования системы бонусов

## Создание фруктов

### Базовое создание фрукта

```python
from libs.game.entitys import Fruit

# Создание фрукта с бонусом роста (по умолчанию)
fruit = Fruit()
# или явно
fruit = Fruit(bonus_type="growth")

print(f"Бонус: {fruit.bonus_type}")      # growth
print(f"Очки: {fruit.scored}")           # 100
print(f"Тип сущности: {fruit.entity_type}")  # Fruit
```

### Создание на карте

```python
from libs.game.entitys import Fruit
from libs.math import Position2

# На сервере: создание и размещение фрукта на карте
fruit = Fruit(bonus_type="growth")
fruit.name = "fruit_001"

# Поместить на карту
map_block = game_server.map_block
fruit.transition_to(map_block)
fruit.position = Position2(100, 150)  # Координаты на карте

# Добавить на пластину карты
plate_position = map_block.get_info_positon(fruit.position)
plate = plate_position[1]
plate.entities.append(fruit)
```

---

## Синхронизация с клиентом

### На сервере

```python
# GameServer отправляет данные фрукта клиенту
def get_entity_dto(self) -> list[EntityToClientDTO]:
    entities_dto = []
    for entity in self.map_block.players_in_game:
        if entity.entity_type == "Fruit":
            entities_dto.append(EntityToClientDTO(
                name=entity.name,
                id=entity.id,
                position=entity.position,
                orientation=entity.orientation,
                visual_action="idle"
            ))
    return entities_dto
```

### На клиенте

```python
from libs.game.entitys import ClientFruit
from libs.dtos import EntityToClientDTO

# Получение данных от сервера
server_data: EntityToClientDTO = ...

# Создание клиентского фрукта
client_fruit = ClientFruit(bonus_type="growth")

# Обновление состояния из сервера
client_fruit.update_from_server(server_data)

# Получить поверхность для отрисовки
surface = client_fruit.get_surface()
# surface теперь готов к отрисовке на экран
```

---

## Отрисовка фруктов

### Интеграция с графическим движком

```python
from libs.animator_controller import EntityAnimator
from libs.math import Size2

# На клиенте: масштабирование фрукта
client_fruit = ClientFruit("growth")

# Установить масштаб (например, на основе камеры)
camera_scale = 2.0
client_fruit.set_scale(camera_scale)

# Получить текущий кадр анимации
surface = client_fruit.get_surface()

# Отрисовка на экран (примерный код)
if surface:
    screen.blit(surface, (client_fruit.position.x, client_fruit.position.y))
```

### Использование с EntityAnimator

```python
# Получить аниматор для фрукта
fruit = Fruit("growth")
animator = fruit.get_animator()

if animator:
    # Установить тип анимации (фрукты используют "idle")
    animator.set_type("idle")
    
    # Получить поверхность для отрисовки на конкретном тике
    surface = animator.get_surface()
```

---

## Сбор фруктов (Механика)

### На сервере (текущая реализация)

```python
from libs.game.game_server import GameServer
from libs.game.entitys import Player, Fruit

# В методе Player.update()
def update(self, game_tick: int):
    # ... логика движения ...
    
    move_result, collected_fruit = self.__move_plate__()
    
    if move_result < 0:
        return  # Столкновение или выход за границы
    
    # Добавить сегмент тела
    self.body.insert(0, Position2(self.position.x, self.position.z))
    
    if move_result == 1 and collected_fruit is not None:
        # Фрукт собран!
        
        # Текущая логика: добавить очки (XP)
        self.add_xp(collected_fruit.scored)
        print(f"Собран {collected_fruit.bonus_type}: +{collected_fruit.scored} XP")
        
        # Удалить фрукт с карты
        _, fruit_plate, _ = self.__get_info_positon__(self.position)
        if collected_fruit in fruit_plate.entities:
            fruit_plate.entities.remove(collected_fruit)
    else:
        # Удалить хвост, так как не было сбора фрукта
        self.body.pop()
```

### Применение бонусов (TODO)

```python
# Пример реализации для будущего
def apply_fruit_bonus(player: Player, fruit: Fruit):
    """Применить бонус от собранного фрукта."""
    
    if fruit.bonus_type == "growth":
        # Увеличить длину змейки на 1
        # (не удалять последний сегмент хвоста)
        pass  # Логика уже частично реализована в update()
    
    elif fruit.bonus_type == "speed":
        # Увеличить скорость временно
        player.speed *= 1.5
        player.speed_boost_ticks = 300  # 5 секунд
    
    elif fruit.bonus_type == "shield":
        # Добавить защиту
        player.shield_active = True
        player.shield_ticks = 600  # 10 секунд
```

---

## Добавление новых типов бонусов

### Пример: Бонус ускорения

```python
# 1. Обновить fruit.py
from typing import Literal

BonusType = Literal["growth", "speed"]

BONUS_TEXTURE_MAP = {
    "growth": "fruit_growth",
    "speed": "fruit_speed",  # Новая текстура
}

BONUS_SCORE_MAP = {
    "growth": 100,
    "speed": 150,  # Больше очков за более полезный бонус
}

# 2. Создать текстуру src/data/images/fruit_speed.png

# 3. Добавить конфиг аниматора
# В src/data/animators/entities/fruit_animator.json:
# {
#   "type": "entity_animator",
#   "data": {
#     "name": "fruit_speed",
#     ...
#   }
# }

# 4. Реализовать применение бонуса
def apply_fruit_bonus(player: Player, fruit: Fruit):
    if fruit.bonus_type == "speed":
        # Реализация ускорения
        original_speed = player.speed
        player.speed *= 1.5
        # Через 5 секунд вернуть обратно
        # ...
```

---

## Работа с аниматором

### Получение поверхности для отрисовки

```python
from libs.game.entitys import ClientFruit

fruit = ClientFruit("growth")

# Получить аниматор
animator = fruit.get_animator()

if animator is None:
    print("Ошибка: аниматор не загружен")
else:
    # Установить размер
    from libs.math import Size2
    animator.set_default_size(Size2(32, 32))
    
    # Установить тип анимации
    animator.set_type("idle")
    
    # Получить кадр для текущего тика
    surface = animator.get_surface()
    
    if surface:
        # Поверхность готова к отрисовке
        print(f"Размер поверхности: {surface.get_size()}")
```

---

## Отладка и тестирование

### Проверка загрузки аниматора

```python
from libs.loaders import entity_animator_loader

# Проверить загружены ли аниматоры фруктов
animator = entity_animator_loader.get("fruit_growth")

if animator is None:
    print("❌ Аниматор 'fruit_growth' не найден!")
    print("Проверьте:")
    print("1. src/data/animators/entities/fruit_animator.json существует")
    print("2. Конфиг содержит name: 'fruit_growth'")
    print("3. Текстура src/data/images/fruit_growth.png существует")
else:
    print("✓ Аниматор загружен успешно")
    print(f"Размер: {animator.default_size}")
```

### Проверка фрукта на карте

```python
from libs.game.entitys import Fruit

# Создать фрукт
fruit = Fruit("growth")

# Проверить атрибуты
print(f"Тип сущности: {fruit.entity_type}")      # Fruit
print(f"Тип бонуса: {fruit.bonus_type}")         # growth
print(f"Очки: {fruit.scored}")                   # 100
print(f"Имя аниматора: {fruit.animator_name}")   # fruit_growth
print(f"ID: {fruit.id}")                         # Уникальный ID
print(f"Позиция: {fruit.position}")              # Position2(0, 0) по умолчанию
```

---

## Интеграция в главный цикл игры

### На сервере

```python
# game_server.py
class GameServer:
    def main(self):
        # Основной цикл сервера
        for player in self.map_block.players_in_game:
            player.update(self.game_tick)
        
        # Фрукты на сервере никогда не "обновляются"
        # Они просто являются статичными сущностями на карте
        # и удаляются при сборе
        
        # Синхронизация с клиентами
        entities_data = self.map_block.get_entity_dto()
```

### На клиенте

```python
# game_client.py
class GameClient:
    def main(self):
        # Получить данные от сервера
        entities_data = self.get_data_from_server()
        
        # Синхронизировать фрукты
        for entity_data in entities_data:
            if entity_data.name.startswith("fruit_"):
                # Обновить позицию и состояние фрукта
                # Отрисовать фрукт
                pass
        
        # Отрисовка всех сущностей, включая фрукты
        self.render()
```

---

## Полный пример: Создание и размещение фрукта

```python
from libs.game.entitys import Fruit
from libs.math import Position2

def spawn_fruit_at_random_location(game_server, bonus_type="growth"):
    """Создать и разместить фрукт в случайной локации."""
    
    # 1. Создать фрукт
    fruit = Fruit(bonus_type=bonus_type)
    fruit.name = f"fruit_{fruit.id}_{bonus_type}"
    
    # 2. Выбрать случайную позицию
    import random
    x = random.randint(50, 300)
    z = random.randint(50, 300)
    fruit.position = Position2(x, z)
    
    # 3. Поместить на карту
    fruit.transition_to(game_server.map_block)
    
    # 4. Добавить на пластину
    plate_pos, plate, height = game_server.map_block.get_info_positon(fruit.position)
    plate.entities.append(fruit)
    
    print(f"✓ Фрукт создан: {fruit.name} at ({x}, {z})")
    return fruit

# Использование
fruit = spawn_fruit_at_random_location(game_server, bonus_type="growth")
```
