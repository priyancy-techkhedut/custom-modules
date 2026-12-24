""""
Module to wraping text based on user inputed width.
Here two ways to wraping text first is by using built-in module
and second is use of nested for loop.
"""""

import textwrap

def wrap(string, max_width):
    # Pass argument in function
    text = textwrap.wrap(string, max_width)
    return "\n".join(text)

result = wrap("rrrrrrrrrrr", 3)
print(result)


# Method-2
string = input("Enter a string: ")
width = int(input("Enter a width: "))

# Iterate loop till length of the string
for char in range(len(string)):
    # Perform number of width iteration
    for i in range(width):
        print(string[char], end=" ")
        char += 1
    print()
    # Add number of width into index
    char += width