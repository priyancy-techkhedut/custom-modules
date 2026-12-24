"""
Module to calculate average of given list of only unique number.
"""

# Function for calculate average
def average(num_set):
    avg = sum(num_set) / len(num_set)
    # Display 3 floating point number
    avg = round(avg, 3)
    return avg

length = int(input("Enter the length of the list: "))
num_list = input("Enter number:").split()

# Convert element of list from string to int
for number in range(len(num_list)):
    num_list[number] = int(num_list[number])

# create object
num_set = set(num_list)

avg_obj = average(num_set)
print(avg_obj)
