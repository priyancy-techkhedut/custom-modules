""" This module is for count character in word

word = str(input("Enter a word: "))
count = 0

for char in word:
    count += 1

print("number of character in word: ",count)  """

# Count word in sentence
text = "apple banana apple mango apple apple banana"
word_list = text.split()
frequency = {}

# Iterate word in list
for word in word_list:
    # Check given word is already in dictionary
    if word in frequency.keys():
        frequency[word] += 1
    else:
        frequency[word] = 1

print(frequency)

