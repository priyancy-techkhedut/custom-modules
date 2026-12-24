""" Module to concat two list and making another new list."""

string_list = ["Hello", "dear"]
string_list2 = [" p", " priyancy"]
new_list = []

for i in string_list:
    for j in string_list2:
        new_list.append(i + j)

print(new_list)


# Concat two list index-wise
string_list = ["m", "na", "i", "priy"]
string_list2 = ["y", "me", "s", "ancy"]
new_list = []

for i, j in zip(string_list,string_list2):
    new_list.append(i + j)

print(new_list)


# iterate two list in which first start from index 0 and second list in reversed order

number_list = [11, 22, 33, 44, 55]
number_list2 = [10, 20, 30, 40, 50]
new_list = []

length1 = len(number_list)
length2 = len(number_list2)
reverse_list = number_list2.reverse()

for number in range(0, length1):
    if number < length1:
        new_list.append(number_list[number])
        print(number_list[number], end=" ")
    if number < length2:
        new_list.append(number_list2[number])
        print(number_list2[number], end=" ")
    print()