
""" module to identify perfect number
    A perfect number is equals to the sum of its proper divisors
"""

number = int(input("Enter any number for check perfect number: "))
sum = 0
# Perfect number must positive number
if number <= 0:
    print("Please enter a positive integer ")
else:
    # Loop from 1 up to number itself
    for i in range(1, number):
        if number % i == 0:
            sum += i
# Check sum and number is equal or not
if sum == number:
    print(f"{number} is perfect number")
else:
    print(f"{number} is not perfect number")



