from libs.snake_ai.model_bot import load_bundle
#пример подключения модельки(актуально для моделек с нестандартным вводом) через псевдокод

# подтянули модельку
bundle = load_bundle("tree_left_v0")
model = bundle["model"]
actions = bundle["actions"]

# костылинг карты(собираем сами какую надо, тут я просто взял весь квадрат)
grid = []
for y in range(-10, 11):
    for x in range(-10, 11):
        cell = PosInfo(x, y)
        if cell == Wall:
            grid.append(Wall)
        elif cell == Snake:
            grid.append(Snake)
        elif cell == Fruit:
            grid.append(Fruit)
        elif cell == Grass:
            grid.append(Grass)
        else:
            grid.append(0)

prediction = int(model.predict([grid])[0])
action = actions[prediction]

# вывод через функции псевдокода(по умолчанию прямо, но командами можем дать поворот + return)
if action == "right":
    Right()
if action == "left":
    Left()