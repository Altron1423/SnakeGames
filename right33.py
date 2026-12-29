def find_alive(m, a, b):
    for j in range(a, b):
        if m[j] is not None:
            return j
    raise ValueError("В блоке нет живого элемента")

def get_match(m, i):
    n = len(m)
    level = 0
    start = 0

    while True:
        matches_on_level = n >> (level + 1)
        if i < start + matches_on_level:
            break
        start += matches_on_level
        level += 1

    p = i - start
    half = 1 << level
    block_start = p * (half << 1)

    left_idx = find_alive(m, block_start, block_start + half)
    right_idx = find_alive(m, block_start + half, block_start + 2 * half)

    return left_idx, right_idx, m[left_idx], m[right_idx]

m = list(range(1, 5))

# В вашем примере проигравшие индексы:
# losers = [1, 3, 4, 6, 0, 7, 5]

for i in range(len(m) - 1):
    l, r, a, b = get_match(m, i)
    print(f"i={i}: [{a}, {b}], ({l}, {r})")
    i = m.index(int(input("Выбывает: ")))
    m[i] = None
    print("m =", m)
res = None
for i in m:
    if i is not None:
        res = i
print(res)