"""  module to calculate the average of the list """

list_items = [1,2,3,4,5]
sum = 0

# Access list item one by one through for loop
for i in list_items:
    sum += i
avg = sum / len(list_items)

print(f"avg of the given list is {avg}")
