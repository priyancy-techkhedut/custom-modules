numbers_list = [10, 20, 30, 40, 50]

def item_compare(n):
    if n[0] == n[-1]:
        return "True"
    else:
        return "False"

result = item_compare(numbers_list)
print(result)