back = False
if (PosInfo(1, 0) == Fruit) or (PosInfo(2,0) == Fruit) or (PosInfo(3,0) == Fruit) or (PosInfo(4,0) == Fruit):
    Right()
else:
    if back:
        Right()
    if PosInfo(0, 1) == Wall:
        back = True
        Right()