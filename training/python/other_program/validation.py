"""
Module to create validate the email-address.
"""
import re

mail = "priyancy@gmail.com"
hash_text = "#Errors   should never #pass silently.  Unless  explicitly silenced."
time = "04:90"

# Validate the Email address
result = re.findall(r'^\w+@\w+\.[a-zA-Z]{2,}$', mail)
if result:
    print("mail is valid")
else:
    print("mail is not valid")

# Finds "#" from given string
hashh = re.findall(r'#\w+', hash_text)
print(hashh)

# Finds 2 or more spaces
space = re.findall(r'\s{2,}', hash_text)
print(space)

# Validate the time in HH:MM formate
validate_time = re.findall(r'(^[01]\d|2[0-3]$)', time)
if validate_time:
    print("time is valid")
else:
    print("time is not valid")