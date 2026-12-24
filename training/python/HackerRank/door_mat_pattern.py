""""
------------.|.------------
---------.|..|..|.---------
------.|..|..|..|..|.------
---.|..|..|..|..|..|..|.---
----------WELCOME----------
---.|..|..|..|..|..|..|.---
------.|..|..|..|..|.------
---------.|..|..|.---------
------------.|.------------
"""""


val = 1
value = 9
for i in range(1, 6):
    for j in range(value):
        print("-", end=" ")
    for k in range(val):
        print(".|.", end=" ")
    for p in range(value):
        print("-", end=" ")
    val = val + 2
    value = value - 2
    print()

print("W E L C O M E".center(39, "-"))

val2 = 9
value2 = 1
for i in range(5, 0, -1):
    for j in range(value2):
        print("-", end=" ")
    for k in range(val2):
        print(".|.", end=" ")
    for p in range(value2):
        print("-", end=" ")
    val2 = val2 - 2
    value2 = value2 + 2
    print()
