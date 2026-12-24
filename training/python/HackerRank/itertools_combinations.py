"""
Module to making all possible combinations of given string with given length.
"""

from itertools import combinations

string, length = input("Enter string and length of the combinations: ").strip().split()

length = int(length)
sort_list = []

# iterate loop until length of the user
for i in range(length + 1):
    # Store all possible i combination in variable result
    result = sorted(combinations(string, i))
    # Print result
    for item in result:
        print("".join(item))