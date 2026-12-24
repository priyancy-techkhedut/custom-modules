"""
    Module to calculate average of present digit in string`
"""

string = "priyancy48"
sum = 0
count = 0

for char in string:
    char = str(char)
    if char.isdigit():
        count += 1
        sum += int(char)

length = len(string)
print(sum)

avg = sum // count

print("Average of present digit in string: ",avg)