""" This module is print every second prime number till list length.
    Prime number is only divisible by 1 and itself
"""
limit = int(input("Enter limit till every second prime number : "))
prime_list = []

# iterate till limit of list
for number in range(1, limit+1):
    count = 0
    for divisor in range(1, number + 1):
        # Check number divided by divisor
        if number % divisor == 0:
            count += 1
    # Check number of divisor is 2 or not
    if count == 2:
        # Number is prime then append into list
        prime_list.append(number)
# Print every second number in list
print(prime_list[::2])


# Print prime number within given range
start = int(input("Enter a number for starting prime number range: "))
end = int(input("Enter a number for ending prime number range: "))

for number in range(start,end + 1):
    for divisor in range(2, number):
        if number % divisor == 0:
            break
    else:
        print(number)


