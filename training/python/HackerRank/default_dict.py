"""

length_list1 = int(input("Enter the length of the first list: "))
length_list2 = int(input("Enter the length of the second list: "))

char_list1 = input("Enter the character according to length: ").split()
char_list2 = input("Enter the character which you want to count: ").split()
"""

length_list1 = 3
length_list2 = 2

char_list2 = ['a', 'b', 'c']
char_list1 = ['a', 'b']

default_dict = dict()

for i in range(len(char_list2)):
    for j in range(len(char_list1)):
        if char_list1[i] == char_list2[j]:
            if j not in default_dict:
                print("default_dict")


print(default_dict)