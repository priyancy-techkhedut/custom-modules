""""
Module to making all possible permutations of string according to given length of number.

"""

from itertools import permutations,product

string = input("Enter any uppercase string: ")
number = int(input("Enter length permutation of element: "))

# Get all sorted permutations of string in size given number
char_list = sorted((permutations(string, number)))

# Access each permutation in string
for p in char_list:
    print("".join(p))

