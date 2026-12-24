"""
    Module to calculate time delta.
"""
from datetime import timedelta, datetime



# given datetime
current_date = datetime.now()
x_date_time = datetime(year=2006, month=8, day=27)


# Difference between two dates
# Get timedelta
timedelta: timedelta = current_date - x_date_time

print(timedelta)
print(type(timedelta))


