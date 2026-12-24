"""
Module to count distinct records and also count each
recodes how many times appears by user-input.
"""

number = int(input("Enter length of list: "))
strlist = []
count_dict = dict()

for i in range(number):
    # Input from user
    string = input("Enter word: ")
    # Store user-input in list
    strlist.append(string)

# Count distinct records
print("distinct recorde: ", len(set(strlist)))

for i in range(len(strlist)):
    # Count each records how many times appears and store inside the dictionary
    count_dict.update({strlist[i]: strlist.count(strlist[i])})

# Access each item by dictionary
for keys in count_dict.items():
    print(keys)