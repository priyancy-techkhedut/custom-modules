students = [['Harry', 37.21], ['Berry', 37.21], ['Tina', 37.2], ['Akriti', 41], ['Harsh', 39]]


    # Initial data
students = [['Harry', 37.21], ['Berry', 37.21], ['Tina', 37.2], ['Akriti', 41], ['Harsh', 39]]

# 1. Get all grades and find the unique second lowest
# set to get unique values, then sort them
grades = sorted(list(set([x[1] for x in students])))
second_lowest_grade = grades[1] # [0] is lowest, [1] is second lowest

# 2. Find names of students with that grade
# list comprehension to filter the names
low_scorers = [x[0] for x in students if x[1] == second_lowest_grade]

# 3. Sort the names alphabetically as per the rules
low_scorers.sort()

for name in low_scorers:
    print(name)

