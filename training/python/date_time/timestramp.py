"""
    Module to get current timestramp by different module like datetime, time,
    calender.
"""

from datetime import datetime
import time
import calendar

# Get timestramp using datetime module
d = datetime(year=2021, month=2, day=17, hour=13, minute=47, second=34)
print("using datetime module",datetime.timestamp(d))

dt = datetime.now()
print("using datetime module",datetime.timestamp(dt))

# Get timestramp using time module
print("using time module:",time.time())

# Get timestramp using calender module
current_gmt = time.gmtime()
print("using calender module:",calendar.timegm(current_gmt))
