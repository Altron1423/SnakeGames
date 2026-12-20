
Grass = 1
Wall = 2
Fruit = 3
Snake = 4
Self = 5

def run(snake, map):
    back = False
    if (map.PosInfo(1, 0) == Fruit) or (map.PosInfo(2,0) == Fruit) or (map.PosInfo(3,0) == Fruit) or (map.PosInfo(4,0) == Fruit):
        snake.Right()
        return
    if (map.PosInfo(-1, 0) == Fruit) or (map.PosInfo(-2,0) == Fruit) or (map.PosInfo(-3,0) == Fruit) or (map.PosInfo(-4,0) == Fruit):
        snake.Left()
        return
    if map.PosInfo(0, 1) == Snake:
        snake.Left()
        return
    else:
        if back:
            snake.Right()
            return
        if map.PosInfo(0, 1) == Wall:
            back = True
            if map.PosInfo(1, 0) == Wall:
                snake.Left()
                return
            snake.Right()
            return
    ...