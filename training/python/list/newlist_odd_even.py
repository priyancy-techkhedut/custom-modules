"""
    This module is for creating new list which is add odd element from first
    list and add even element from second list
"""
odd_list = [10, 13, 14, 17, 20, 29]
even_list = [23, 56, 59, 32, 90, 45]
new_list = []


for i in range(len(odd_list)):
    # Check in to odd_list for number is odd or not
    if odd_list[i] % 2 != 0:
        # Append into new list
        new_list.append(odd_list[i])

for i in range(len(even_list)):
    if even_list[i] % 2 == 0:
        new_list.append(even_list[i])

print(new_list)