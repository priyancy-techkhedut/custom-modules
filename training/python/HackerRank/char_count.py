"""
Module to create for count character in string.
Print only 3 highest character with its total count of characters.
"""

string = "shhoone"
count_dict = {}

for char in string:
    count = string.count(char)
    count_dict[char] = count

numbers = count_dict.values()
sorted_numbers = sorted(numbers)

print(count_dict)


