"""
Module to create explore infinite iterators example.
There are three types of iterators:count, cycle, repeat
"""
from itertools import count, cycle, repeat

# Count from given number and stepping
for num in count(10, 2):
    if num > 20:
        break
    print(num)

# For repeat cycle until given range
cycle_result = cycle(["a","h", "k", "l"])
for _ in range(7):
    print(next(cycle_result))

# For repeat word
for i in repeat("alret", 2):
    print(i)