"""
Module to get date from user and print the weekday on that specific date.
"""

import calendar
from datetime import datetime

datee = input("Enter date in format dd/mm/yyyy  : ")

# Convert string into datetime object
date_obj = datetime.strptime(datee, "%d/%m/%Y")

# Get weekday from date_obj
print(calendar.day_name[date_obj.weekday()])