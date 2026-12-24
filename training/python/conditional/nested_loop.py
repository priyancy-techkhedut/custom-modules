""" Perform the following conditional actions:

If  is odd, print Weird
If  is even and in the inclusive range of  to , print Not Weird
If  is even and in the inclusive range of  to , print Weird
If  is even and greater than , print Not Weird

Constraints
1<=n<=100
"""

number = int(input("enter a number: "))
if 1 <= number <= 100:
    if number % 2 == 0:
        if 2 <= number <= 5:
            print(" not Weird")
        elif 6 <= number <= 20:
            print("Weird")
        else:
            print("Not Weird")
    else:
        print("Weird")
else:
    print("please enter between 1 and 100")