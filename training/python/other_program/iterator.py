import sys

# Iterator using __next()__
number_list = [1,2,3,4,5,6]
it = iter(number_list)
print(it.__next__())
print(it.__next__())

squre_list = [1, 4, 9, 16, 25]
iter_obj = iter(squre_list)
try:
    for n in iter_obj:
        print(next(iter_obj))
except StopIteration:
    print("StopIteration")
    sys.exit()