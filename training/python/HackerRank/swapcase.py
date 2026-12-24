""""
Module to changing the case of character.If character is in lowercase then 
changed into uppercase and vice-versa.
"""""

str_list = input("Enter any string: ")
new = ""

for item in range(len(str_list)):
    # Check given char is uppercase or not
    if str_list[item].isupper():
        new += str_list[item].lower()
    # Check given char is lowercase or not
    if str_list[item].islower():
        new += str_list[item].upper()
    # Check given char is space or not
    if str_list[item].isspace():
        new += " "

print(new)
