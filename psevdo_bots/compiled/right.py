
Void = 0
Wall = 10
SelfHead = 11
SelfSegment = 12
Other = 13
OtherSegment = 14
Snake = 15
Fruit = 20
Fruit1 = 21
Fruit2 = 22
Fruit3 = 23
Fruit4 = 24
Fruit5 = 25
Пусто = 0
Стена = 10
СвояГолова = 11
СвоёТело = 12
ЧужаяГолова = 13
ЧужоеТело = 14
Змея = 15
Фрукт = 20
Фрукт1 = 21
Фрукт2 = 22
Фрукт3 = 23
Фрукт4 = 24
Фрукт5 = 25

def run(snake, map):
    back = False
    for dist in range(1, 8):
        if map.PosInfo(dist, 0) == Wall or map.PosInfo(dist, 0) == Snake:
            break
        if map.PosInfo(dist, 0) == Fruit:
            snake.Right()
            return
    for dist in range(1, 8):
        if map.PosInfo(-dist, 0) == Wall or map.PosInfo(-dist, 0) == Snake:
            break
        if map.PosInfo(-dist, 0) == Fruit:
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