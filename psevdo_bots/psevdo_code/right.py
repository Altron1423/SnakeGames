back = False
for dist in range(1, 8):
    if PosInfo(dist, 0) == Wall or PosInfo(dist, 0) == Snake:
        break
    if PosInfo(dist, 0) == Fruit:
        Right()
for dist in range(1, 8):
    if PosInfo(-dist, 0) == Wall or PosInfo(-dist, 0) == Snake:
        break
    if PosInfo(-dist, 0) == Fruit:
        Left()
if PosInfo(0, 1) == Snake:
    Left()
else:
    if back:
        Right()
    if PosInfo(0, 1) == Wall:
        back = True
        if PosInfo(1, 0) == Wall:
            Left()
        Right()