"""
Module to create test cases upto n terms.
If any error occurs then it handles by exception, otherwise it execute normally.
"""


n = int(input("Enter a number for test cases: "))

for i in range(1, n + 1):
    try:
        print(f"Enter a value for {i} test cases")

        a = int(input("Enter value: "))
        b = int(input("Enter another value: "))

        c = a // b
        print(c)
    except Exception as e:
        print(e)


