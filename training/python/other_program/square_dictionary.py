""" This module shows square of the number."""

limit = int(input("Enter limit: "))
square = {}

# Iterate loop till limit number
for number in range(1, limit+1):
    square[number] = number * number

print(square)