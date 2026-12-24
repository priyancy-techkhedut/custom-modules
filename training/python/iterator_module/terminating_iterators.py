"""
Module to create different methods of the collections.
"""

from collections import namedtuple, deque, defaultdict


# Doesn't throw key-error
scores = defaultdict(int)
scores['Alice'] += 10
print(scores['Alice'])
print(scores['Bob'])

# Define the structure: Name is 'Point', fields are 'x' and 'y'
Point = namedtuple('Point', ['x', 'y'])
p1 = Point(10, 20)
print(p1.x)
print(p1.y)

# List as deque to fast add and remove items in front
queue = deque(['Alice', 'Bob'])
queue.append('Charlie')
queue.appendleft('Dave')

print(queue)
