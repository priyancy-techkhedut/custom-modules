"""
Module to create own custom iterators.
To create custom module have to defined __iter__() and __next__().
"""

class square:
    def __init__(self):
        self.value = 0
    def __iter__(self):
        print(type(self))
        return self

    def __next__(self):
        self.value += 1
        return self.value ** 2

sq = square()
count = 0
for i in sq:
    print(i)
    if count == 10:
        break
    count += 1