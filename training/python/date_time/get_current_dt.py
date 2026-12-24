"""
    Module to get current date and time in to different way.
"""

from datetime import datetime
from datetime import date
import time
from datetime import timezone
import pytz

# Using datetime module
now = datetime.now()
print(now)
print("using datetime class :",now.date())
print(now.time())

print(now.year)
print(now.month)
print(now.day)


# Using date class
today = date.today()
print("using date class :",today)


# Using time class (number of second)
print("using time module in seconds:",time.time())

# Using time module but in human readable formate
print("using time module (ctime):",time.ctime())

# Using time module struct_time formate
t = time.localtime()
print("using localtime():",t)
# Access year,month..
print('Current Time:', t)
print('Year:', t.tm_year)
print('Month:', t.tm_mday)
print('Day:', t.tm_mday)

print('Minutes:', t.tm_min)
print('Hours:', t.tm_hour)
print('Seconds:', t.tm_sec)


# Get UTC timezone
print("UTC time:",datetime.now(timezone.utc))

# Get any specific timezone
print("kolkata timezone:",datetime.now(pytz.timezone('Asia/Kolkata')))

# UTC and GMT time is same timezone in greenwich
print("GMT time",time.gmtime())