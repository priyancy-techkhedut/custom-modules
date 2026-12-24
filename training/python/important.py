#Don’t use spaces around the = sign when used to indicate a keyword argument,
#The any() function returns False if all elements are false. not False then converts this result to True.

"""
statement:
1)multiline
2)compound
3)simple (pass,return,del,expression,import,continue)

comment:
1) singleline
2) multiline
3) rules
4) docstring

variable:
1)mutable & immutable
2)types
3)delete variable
4)constant
5)variable scope
6)reference object
7)pack and unpack variables

remaining: calender,
program :Only accept a number as input

## inheritance, polymorphism, exception, abstract
"""""


from itertools import combinations

string = "abc"
length = 3

length = int(length)
sort_list = []
new = []

for j in range(length + 1):
     sort_list = sorted(combinations(string, j))
     new.extend(sort_list)

for item in sort_list:
    print("".join(item))

from itertools import combinations

# 1. Take input (e.g., "HACK 2")
data = input("Enter string and max length: ").split()
S = sorted(data[0])  # Sorting ensures alphabetical order
max_k = int(data[1])

# 2. Loop from length 1 up to (and including) max_k
for length in range(1, max_k + 1):
    # Generate all combinations for the current length
    res = combinations(S, length)

    # 3. Print each combination joined as a string
    for c in res:
        print("".join(c))








