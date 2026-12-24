"""
Module to create set based on user input and performs number of command user-input.
In the command user choices either remove or pop or discard method with deleting item.
"""

length = int(input("Enter length of the set:"))

numbers =input("Enter set-item within single line:").strip().split()

numbers = list(map(int, numbers))

cmd_number = int(input("Enter number os command :"))

for i in range(cmd_number):
    # get name of the method and set-item
    cmd_name, item = input("Enter any deleting set method and set-item: ").strip().split()
    item = int(item)

    # Matching user input with methods
    if cmd_name == "remove":
        numbers.remove(item)
    elif cmd_name == "pop":
        numbers.pop(item)
    else:
        numbers.discard(item)


print(sum(numbers))