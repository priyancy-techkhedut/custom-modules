""" Module for count the vowels in given string"""

word = input("Enter a word: ")
vowels = "aeiouAEIOU"
count = 0

for i in word:
    # Check the character is vowel or not
    if i in vowels:
        count += 1
print("Number of the vowels :"+count)