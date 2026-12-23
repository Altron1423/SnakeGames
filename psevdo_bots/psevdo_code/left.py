for dist in range(1, 8):
    if PosInfo(-dist, 0) == Wall or PosInfo(-dist, 0) == Snake:
        break
    if PosInfo(-dist, 0) == Fruit:
        Left()
for dist in range(1, 8):
    if PosInfo(dist, 0) == Wall or PosInfo(dist, 0) == Snake:
        break
    if PosInfo(dist, 0) == Fruit:
        Right()
if PosInfo(1, 0) == Snake:
    Right()
if PosInfo(0, 1) == Snake:
    Left()
if PosInfo(0, 1) == Wall:
    if PosInfo(-1, 0) == Wall:
        Right()
    Left()