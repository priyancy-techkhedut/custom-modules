"""
This module is use for explore different method of the collection module.
.
"""

from collections import namedtuple
from collections import Counter, OrderedDict
from collections import defaultdict
from collections import deque, ChainMap


# In Named tuple we can give name of the position so that we access item by its name.
book = namedtuple('book', ['name', 'price'])
my_book = book(name='alice to the land', price=130)
print(my_book.name)
print(my_book.price)
print(type(my_book))

# Count the item
count = Counter(my_book)
print(count)

# Doesn't throw an key-error even if key doesn't exist
default_dt = defaultdict(int)   # Specify default value is an integer
default_dt['alice'] = 2
print(default_dt['alice'])
print(default_dt['bob'])

# Add and remove the item from both sides (start and end)
dequ = deque([2, 4, 5])
dequ.appendleft(3)
dequ.append(1)
print(dequ)

# Convert into single unit
l1 = [8, 9]
l2 = [3 ,5]
chain_map = ChainMap(l1, l2)
print(chain_map)

# In the ordered dict order is matter
order_dt = OrderedDict({1: 1001, 2: 1002})
order_dt2 = OrderedDict({2: 1002, 1: 1001})
if order_dt == order_dt2:
    print("true")
else:
    print("false")