"""
    Module for find division frequency of given number

"""

number = int(input("Enter a number: "))
count = 0

# The loop continues as long as value is 10 or greater
while number >= 10:
        number = number / 3
        count += 1

print(" Total iteration required: ", count)


