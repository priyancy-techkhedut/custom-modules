""" This module for get number list as input   """

# Input as a list
number_list = input("Enter a list: ").split()
print(number_list)
print(type(number_list))

# Convert input data in to int because input() default take input as string
for number in range(len(number_list)):
    number_list[number] = float(number_list[number])

print(number_list)
print(type(number_list))
print(sum(number_list))

# Method - 2

length = int(input("Enter a length of the list: "))
number_list = []

# Iterate loop till number of elements in list
for i in range(1, length + 1):
    element = input("Enter element of list :")
    # Append element to list
    number_list.append(element)

print(number_list)


# Input list as string
number_list = input("Enter a string: ").split()
print(number_list)

for number in number_list:
    print(number)

