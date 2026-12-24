"""
    Module for count digit,alphabet and special character.
    Count digit by isdigit(), alphabet by isalpha().
"""

string = input("Enter a string: ")
count_digit = 0
count_alpha = 0
count_symbol = 0

for char in string:
    if char.isdigit():
        count_digit += 1
    elif char.isalpha():
        count_alpha += 1
    else:
        count_symbol += 1

print(" digit:",count_digit)
print(" character:",count_alpha)
print(" symbol:",count_symbol)

# Check all char available in string2
str = "r"
str1 = "priyancy"

if str in str1:
    print("true")
else:
    print("false")

