""" Module for collection of all piramid pattern."""

"""
* * * * *
* * * *
* * *
* *
*
"""
for i in range(5, 0, -1):
    for j in range(i):
        print("*", end=" ")
    print()
print()


"""
        *
      * *
    * * * 
  * * * * 
* * * * *
"""
for i in range(1, 6):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for  j in range(1, i + 1):
        print("*", end=" ")
    print()
print()


"""
 *
 * *
 * * *
 * * * *
 * * * * *
"""
for i in range(1, 6):
    for j in range(1, i+1):
        print("*", end=" ")
    print()
print()


"""
* * * * *
  * * * *
    * * *
      * *
        *
"""
for i in range(5, 0, -1):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i +1):
        print("*", end=" ")
    print()
print()


"""
* 
* * 
* * * 
* * * * 
* * * * *
* * * *
* * *
* *
*
"""
for i  in range(1, 6):
    for j in range(1, i+1):
        print("*", end=" ")
    print()
for i in range(4, 0, -1):
    for j in range(1, i+1):
        print("*", end=" ")
    print()

"""
        * 
      * * * 
    * * * * * 
  * * * * * * * 
* * * * * * * * * 

"""
val = 1
for i  in range(1, 6):
    for j in range(5, i, -1):
        print(" ", end=" ")
    for k in range(val):
        print("*", end=" ")
    val = val + 2
    print()


"""
5 4 3 2 1
5 4 3 2
5 4 3
5 4
5
"""
for i in range(5, 0 ,-1):
    for j in range(i, 0, -1):
        print(j, end=" ")
    print()
print()


"""
5 5 5 5 5
4 4 4 4
3 3 3
2 2 
1
"""
for i in range(5, 0, -1):
    for j in range(i):
        print(i, end=" ")
    print()
print()


"""
1 1 1 1 1
2 2 2 2
3 3 3
4 4
5
"""
for i in range(5, 0, -1):
    for j in range(1, i + 1):
        print(6 - i, end=" ")
    print()
print()


"""
1 2 3 4 5
1 2 3 4
1 2 3
1 2
1
"""
for i in range(5, 0, -1):
    for j in range(1, i + 1):
        print(j, end=" ")
    print()
print()


"""
5 4 3 2 1
4 3 2 1
3 2 1
2 1
1
"""

for i in range(5, 0, -1):
    for j in range(i, 0 ,-1):
        print(j, end=" ")
    print()


"""
1
2 2
3 3 3
4 4 4 4
5 5 5 5 5

"""

for i in range(1, 6):
    for j in range(1, i+1):
        print(i, end=" ")
    print()
print()


"""
1
1 2
1 2 3 
1 2 3 4
1 2 3 4 5
"""
for i in range(1, 6):
    for j in range(1, i + 1):
        print(j, end=" ")
    print()
print()
"""
5
4 4
3 3 3
2 2 2 2
1 1 1 1 1
"""
for i in range(1, 6):
    for j in range(1, i + 1):
        print(6 - i, end=" ")
    print()
print()


"""
5
5 4
5 4 3
5 4 3 2
5 4 3 2 1
"""
for i in range(1, 6):
    for j in range(5, 5 - i, -1):
        print(j, end=" ")
    print()
print()


"""
        1
      2 2
    3 3 3
  4 4 4 4
5 5 5 5 5
"""
for i in range(1, 6):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i +1):
        print(i, end=" ")
    print()
print()


"""
        5
      4 4
    3 3 3
  2 2 2 2
1 1 1 1 1
"""
for i in range(1, 6):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i +1):
        print(6 - i, end=" ")
    print()
print()

"""
        1
      1 2
    1 2 3
  1 2 3 4
1 2 3 4 5
"""
for i in range(1, 6):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i +1):
        print(j, end=" ")
    print()
print()

"""**
        5
      4 5
    3 4 5
  2 3 4 5
1 2 3 4 5
"""
for i in range(5, 0, -1):
    for k in range(1, i):
        print(" ", end=" ")
    for j in range(i, 5 +1):
        print(j, end=" ")
    print()
print()


"""
1 1 1 1 1
  2 2 2 2
    3 3 3
      4 4
        5
"""
for i in range(5, 0, -1):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i +1):
        print(6 - i, end=" ")
    print()
print()


"""
5 5 5 5 5
  4 4 4 4
    3 3 3
      2 2
        1
"""
for i in range(5, 0, -1):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i +1):
        print(i, end=" ")
    print()
print()


"""
5 4 3 2 1
  4 3 2 1
    3 2 1
      2 1
        1
"""
for i in range(5, 0, -1):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i + 1):
        print((i + 1) - j, end=" ")
    print()
print()

"""
1 2 3 4 5
  1 2 3 4
    1 2 3
      1 2
        1
"""
for i in range(5, 0, -1):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i + 1):
        print(j, end=" ")
    print()
print()


"""
1
2 3
4 5 6
7 8 9 10
"""
value = 1
for i in range(1, 6):
    for j in range(1, i + 1):
        print(value, end=" ")
        value += 1
    print()


"""
      1
    2 3
  4 5 6
7 8 9 10
"""
val = 1
for i in range(1, 5):
    for k in range(5, i, -1):
        print(" ", end=" ")
    for j in range(1, i + 1):
        print(val,end=" ")
        val += 1
    print()

"""
1 2 3 4 
  5 6 7
    8 9
      10
"""
val = 1
for i in range(4, 0, -1):
    for k in range(4, i, -1):
        print(" ", end=" ")
    for j in range(1, i + 1):
        print(val, end=" ")
        val += 1
    print()




































