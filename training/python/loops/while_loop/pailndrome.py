"""
    This module is for checking given number is palindrome or not.
    Palindrome number meanas reads the same from backward or forward.
"""
number = int(input("Enter a number for check palindrome: "))
# Convert datatype of number
s_number = str(number)
# Reverse of given number
reverse_number = s_number[::-1]

# Checking original number and reversed number
if s_number == reverse_number:
    print(f"{number} is Palindrome number")
else:
    print(f"{number} is not palindrome number.")



# Method-2

number = int(input("Enter a number: "))
temp = number
reversed_num = 0

# Iterate loop while number is not negative
while number > 0:
    # Get the last digit
    digit = number % 10
    # Multiply by 10 to reversed_num and add digit
    reversed_num = (reversed_num * 10) + digit
    # Remove the last digit
    num = number // 10

if temp == reversed_num:
    print(f"{temp} is Palindrome number")
else:
    print(f"{temp} is not palindrome number.")




