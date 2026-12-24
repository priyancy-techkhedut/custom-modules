""" Module to made of an input string’s first, middle, and last character."""

string = input("Enter any string: ")
new_string = ""

# get first character of string
new_string += string[0]

# get middle character of string
length = len(string)
new_string += string[length//2]

new_string += string[-1]

print("First, last and middle char:",new_string)

# Create new string of middle 3 character of string

new_str = ""

new_str += string[(length//2) - 1]
new_str += string[length//2]
new_str += string[(length//2) + 1]

print("Middle 3 char: ",new_str)


### Append new string in the middle of a given string

string_1 = input("Enter a string: ")
string_2 = input("Enter another string: ")

middle_char = (len(string_1)) // 2

x = string_1[:middle_char]
y = string_1[middle_char:]

x += string_2
x += y
print(x)


###  Create a new string made of the first, middle, and last characters of each input string


str1 = "Japan"
str2 = "America"
new_str = ""

new_str += str1[0]
new_str += str2[0]

new_str += str1[len(str1) // 2]
new_str += str2[len(str2) // 2]

new_str += str1[-1]
new_str += str2[-1]

print(new_str)

# Lower case character come first then uppercase character

string = "PRiyaNcY"
new_str = ""

for char in string:
    if char.islower():
        new_str += char
for char in string:
    if char.isupper():
        new_str += char

print(new_str)

# first char of first of string second char of last of second string

str1 = "ooooo"
str2 = "lllll"
new_str = ""

s1_length = len(str1)
s2_length = len(str2)

if s1_length > s2_length:
    length = s1_length
else:
    length = s2_length

str2 = str2[::-1]

for char in range(length):
    if char < s1_length:
        new_str += str1[char]
    if char < s2_length:
        new_str += str2[char]

print(new_str)