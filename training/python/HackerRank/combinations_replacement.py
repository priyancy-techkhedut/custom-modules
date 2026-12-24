"""
Module to making all possible combinations of string according to given length of number.
Combinations_with_permutations allows to repeats item and pair item with itself.
"""

from itertools import combinations_with_replacement

# Get string and size of combination
num_str, size = input("Enter any word and size of iteration:").split()

size = int(size)

num_str = num_str.upper()

# Get all possible combinations
combination_list = sorted(combinations_with_replacement(num_str, size))

# Display each combination in new line
for combination in combination_list:
    print("".join(combination))