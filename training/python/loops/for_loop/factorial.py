""" Module for calculate factorial.

"""

number = int(input("Enter a number for calculate factorial: "))
factorial = 1

# Iterate loop from 1 to the given number
for i in range(1, number + 1):
    # Multipy by current number
    factorial *= i
print(f"The factorial of {number} is a {factorial}")

