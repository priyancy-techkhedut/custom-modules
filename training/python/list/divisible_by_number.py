numbers_list = [10, 27, 78, 30, 42]
divisible_list = []

for i in range(len(numbers_list)):
    if numbers_list[i] % 5 == 0:
        divisible_list.append(numbers_list[i])

print(divisible_list)
