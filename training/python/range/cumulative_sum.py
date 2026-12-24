
""" This module for cumulative sum of given numbers.
    In cumulative_sum adding number as iterating number from
    start_number to end_number.
"""

start_number=int(input("Enter the starting number :"))
end_number=int(input("Enter the ending number :"))
cumulative_sum = 0

# iterate loop from start_number to end_number
for i in range(start_number,end_number+1):
    cumulative_sum = i + cumulative_sum
print(f"cumulative sum from {start_number} to {end_number} : {cumulative_sum}")