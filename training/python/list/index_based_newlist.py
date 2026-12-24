"""
    Module to create index based new list means new list first take index
    of first list in index 0 then second list in index 0 and then so on.
"""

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

squre = [(lambda x : x * 2)(x) for x in number_list]
print(squre)