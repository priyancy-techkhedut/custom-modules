"""
Module to add country name into set based on user-input.
Also calculate the unique records in set by len() function.
"""

number = int(input("Enter length of the set: "))
country_set = set()

# Iterate loop till user-input
for i in range(number):
    country = input("Enter country name: ")
    # Add country into set
    country_set.add(country)

# Find unique records by len() function
print("length of set is",len(country_set))
