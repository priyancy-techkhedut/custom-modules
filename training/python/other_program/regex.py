"""
Module to create for exploring methods of re module.
Search() is searching in all string where match() is return only first match.
"""

import re

find_vowels = "Errors should never pass silently. Unless explicitly silenced."

# Searching string in anywhere and return only first occurrence
vowels = re.search(r'\b[aeiouAEIOU]\w+', find_vowels)

# Searching in anywhere and return all matches occurrence i
vowel = re.findall(r'\b[aeiouAEIOU]\w+', find_vowels)

# Only search string in the beginning
vowell = re.match(r'\b[aeiouAEIOU]\w+', find_vowels)

print(vowels)
print(vowel)
print(vowell)

#