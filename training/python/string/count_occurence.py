""" module to Count occurrence in string.
    String is iterate through for loop and check in dictionary already exist or not.
"""


string = "priyancy"

frequency = {}

for char in string:
    if char in frequency:
        frequency[char] += 1
    else:
        frequency[char] = 1

print(frequency)