""" This module is for count the exponent of given value of base and power.
    Exponent is value of base multiply by number of power times."""

# For calculate the exponent of given value
def exponent(b , p):
    exp = 1
    for i in range(p):
        exp *= b
    return exp

base = int(input("Enter base:"))
power = int(input("Enter power:"))

print("exponents: ", exponent(base, power))