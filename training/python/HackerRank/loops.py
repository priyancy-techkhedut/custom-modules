"""
    Module to print only square of numbers till given number.
    In nested for loop checks the i and j is same then it returns square.
"""
number = int(input("Enter a number: "))

# Iterate loop till given number
for i in range(0, number):
    print(i * i, end=" ")