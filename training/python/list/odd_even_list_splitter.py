"""
    This module id for split list in even list or odd list.

"""
number_list = input("Please enter a number: ").split()


odd_list = []
even_list = []

for i in range(0,len(number_list)):
    number_list[i] = int(number_list[i])

    if number_list[i] % 2 == 0:
        even_list.append(number_list[i])
    else:
        odd_list.append(number_list[i])

print("odd_list : ", odd_list)
print("even_list : ", even_list)
