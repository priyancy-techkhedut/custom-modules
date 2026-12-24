"""
Module to find GCD of given two number.
GCD is also divided by given two numbers.
"""


number1 = int(input("Enter a number: "))
number2 = int(input("Enter another number: "))

common_divisors = []

# Loop from 1 up to the smaller of the two numbers
limit = min(number1, number2)
print(limit)
for i in range(1, limit + 1):
    # If 'i' divides BOTH numbers perfectly, it is a common divisor
    if number1 % i == 0 and number2 % i == 0:
        common_divisors.append(i)

# The last number added to the list is the Greatest
print("Common Divisors:", common_divisors)
# Access greatest coman divisor
print("GCD is:", common_divisors[-1])

