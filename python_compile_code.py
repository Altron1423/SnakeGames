
Grass = 1
Wall = 2
Fruit = 3
Snake = 4
Self = 5

def run(snake, map):
    pf = map.PosInfo(1,0)
    if pf == Fruit:
        snake.Right()
        return
    if 0:
        if map.PosInfo(0, 1) == Wall:
            snake.Left()
            return
    else:
        if map.PosInfo(0, 1) == Wall:
            snake.Right()
            return
    ...