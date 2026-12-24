""" module for list comprehension """

number_list = [1, 2, 3, 4, 5, 6]
cube_list = []

# Calculate cube of element of list and append into another list
cube = [x**3 for x in number_list]

print(cube)