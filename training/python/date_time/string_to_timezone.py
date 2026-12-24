"""
    Module to convert string datetime to utc offset date
"""

from datetime import datetime

# Date string with UTC Offset.
date_str = "23/Feb/2021:09:15:26 +0200"
# %z to convert UTC offset to date
dt_obj1 = datetime.strptime(date_str, "%d/%b/%Y:%H:%M:%S %z")
print("Date Object With UTC offset::", dt_obj1)

# Date String with Timezone Name.
date_str2 = "23/Feb/2012:09:15:26 +0900"
# %Z %z to convert string with timezone to date
dt_obj2 = datetime.strptime(date_str2, "%d/%b/%Y:%H:%M:%S %z")
print("Date Object With Timezone Name::", dt_obj2)