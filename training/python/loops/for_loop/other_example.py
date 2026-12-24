"""in this module covered all programs regrading for loops."""


#calculate the square of each number in list
list1 = [1,2,3,4,5,6]
for i in list1:
    square = i * i
    print(f"square of {i} is {square}")


#Use for loop to generate a list of numbers from 9 to 50 divisible by 2.
list3 = []
for i in range(9, 51):
    if i % 2 == 0:
        list3.append(i)
print(f"all number from 9 to 50 which divisible by 2 : {list3}")

#for loop with continue statement
str1="mariya mennan"
count = 0
for i in str1:
    if i != 'm':
        continue
    else:
        count += 1
print(" total number of m is :",count)

# Print table of a first 5 numbers using for loop and while loop
i = 1
while i <= 5:
    for j in range(1, 10):
        print(f"{i} * {j} = {i * j}")
    i += 1

#print number which are not in list
list7 = [1,3,4,5,9]
for i in range(1, 11):
    if i not in list7:
        print(i, end=' ')
print()

#print only even index in list
str1 = "priyancy"
for i in range(1,len(str1),2):
    print(str1[i])

word = str(input("Enter string :"))
removed_number = int(input("Enter a number of removed character from string :"))

# Function for remove character
def remove_char(string, removed_number: int):
    # if Entered number is greater than the string length then not perform any action
    if len(string) > removed_number:
        return "Error: please enter number less than the string length.!"
    else:
        print("original string :" +string)
        # Remove character by using slicing
        updated_str = string[removed_number:]
        return updated_str

result = remove_char(word, removed_number)
print(result)

from itertools import chain
# Concatenate ranges
new_range = chain(range(5), range(5, 10))
for num in new_range:
    print(num, end=' ')
# Output 0 1 2 3 4 5 6 7 8 9

print(sum(range(10)))

# Replace with underscore
sentence = input("Enter a sentence: ")
print(sentence.replace(" ", "_"))

# Find user input any digit in string
sentence = input("Enter a sentence: ")
flag = 0

for char in sentence:
    if char.isdigit():
        flag = True

print("given string contains digit: ",flag)

# Capitalize first letter of each word
sentence = input("Enter a sentence: ")
sentence_list = []

for word in sentence.split():
    sentence_list.append(word.capitalize())

print(sentence_list)

# Remove word which length is less than 3 char and remaining words are uppercase
words = ["apple", "bat", "cherry", "dog", "elderberry"]
filtered_words = []

for word in words:
    if len(word) > 3:
        filtered_words.append(word.upper())
print(filtered_words)

#  print must be divisible by five,greater than 150 then skip,greater than 500, then stop the loop
numbers = [10, 45, 89, 145, 80, 508, 85]
filter_list = []

for number in numbers:
    if number > 500:
        break
    else:
        if number % 5 == 0 and number < 150:
            filter_list.append(number)

print(filter_list)

#reversed list
list1 = [10, 20, 30, 40, 50]

size = len(list1) - 1
for i in range(size, -1, -1):
    print(list1[i])

# Find highest and lowest value in number
num = int(input("enter number "))
num_set = set(str(abs(num)))
print( max(num_set))
print(min(num_set))


# Find the square root
number = int(input("enter any number for sqaure root:"))

for i in range(1, number):
    if (i * i) == number:
        print(i)

# Find hash value of two value
n = int(input("enter a number: "))
t = tuple(map(int, input().split()))
print(hash(t))

# Change character of a string
def change_item(str_list, index_no, char):
    str_list = list(str_list)
    str_list[index_no] = char
    string = "".join(str_list)
    return string

result = change_item("priyancy", 3, "Y")
print(result)

# Count substring
string = input("enter string: ")
sub_string = input("enter sub string: ")

result = string.count(sub_string)
print(result)