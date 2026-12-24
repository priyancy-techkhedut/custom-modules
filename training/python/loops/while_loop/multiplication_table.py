""" module for Multiplication table of given number """

number = int(input("Enter a number: "))

i = 1
# iterate 1 to 10 and number is multipy by i
while i <= 10:
    print(f" {number} * {i} = {number * i}")
    i += 1

# Using for loop print multiplication table

for i in range(1, 11):
    print("multiplication table of", i, "is:")
    for j in range(1, 11):
        print(f"{i} x {j} = {i * j}")
    print()

