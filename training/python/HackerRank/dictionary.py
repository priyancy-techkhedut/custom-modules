"""
Module to calculate same item if dictionary exists.
Ordered dictionary is not override duplicate key-value.
Therefore, calculation of duplicate keys are possible with ordered dictionary.
"""

from collections import OrderedDict

dict_item = {}

n = int(input("Enter n terms: "))
final_dict = OrderedDict()

for i in range(n):
    key, value = input("Enter item: ").split()
    value = int(value)

    if key in final_dict:
        final_dict[key] += value
    else:
        final_dict[key] = value

print(dict_item)
print(final_dict)









