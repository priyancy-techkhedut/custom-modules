"""
    This module is for printing fibonacci series.
    Fibonacci series means each number is sum of two previous number.
"""

length = int(input("Enter length of fibonacci series:"))

previous_number = 0
current_number = 1
next_number = 0

# iterate till number of length given by user
for i in range(1, length + 1):
    print(previous_number, end=" ")
    # Calculate sum of previous two number
    next_number = previous_number + current_number
    # Update value for next iteration
    previous_number = current_number
    current_number = next_number