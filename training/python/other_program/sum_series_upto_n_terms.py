"""
    Module to calculate the sum of series upto n terms.
    if n=2 and terms=5 then 2+22+222+2222+22222=2469
"""

digit = input("enter the any digit:")
terms = int(input("enter the number of terms:"))
sum = 0
str_num_terms =   " "

for i in range(1, terms + 1):
    str_num_terms = digit * i
    sum += int(str_num_terms)

print(sum)

