""" This module is shown given year is leap year or not.
    leap year is divisible by 4 and not divisible by 100 or
    also divisible by 400.


"""

year = int(input("Enter year: "))

if year % 4 == 0 and year % 100 != 0 or year % 400 == 0:
    print("leap year")