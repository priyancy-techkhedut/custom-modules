

# Find last word emma of index number

text = "Emma is a data scientist who knows Python. Emma works at google."
print(text.rfind("Emma"))

# Remove none value from the list
str_list = ["Emma", "Jon", "", "Kelly", None, "Eric", ""]
new_list = []

for item in str_list:
    if item:
        new_list.append(item)
print(str_list)

# Remove all character except digit

string = "i am 19 year old,i born in year 2006."
new_char = ""

for char in string:
    if char.isdigit():
        new_char += char
print(new_char)

# Find words which are contains both alphabet and digit

str = "priyancy27 is data scientist2 and ai expert."
list_str = str.split(" ")
res = []

for item in list_str:
    if any(char.isalpha() for char in item) and any(char.isdigit() for char in item):
        res.append(item)
print(res)

# Replace each special character with "#" symbol
import string
str = "flvm 7&3b ytgv 5%"

for i in string.punctuation:
        str = str.replace(i, "#")
print(str)




