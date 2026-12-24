val = 1
for i  in range(1, 6):
    for j in range(5, i, -1):
        print(" ", end=" ")
    for k in range(val):
        print("*", end=" ")
    val = val + 2
    print()

val2 = 7
for i  in range(4, 0, -1):
    for j in range(5, i, -1):
        print(" ", end=" ")
    for k in range(val2):
        print("*", end=" ")
    val2 = val2 - 2
    print()
