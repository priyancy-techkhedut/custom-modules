""" This module for changing number into reversed number."""


number = int(input("Enter a number: "))

temp = number
reversed_number = 0

while temp > 0:
    digit = temp % 10
    reversed_number = reversed_number * 10 + digit
    temp = temp // 10

print(reversed_number)