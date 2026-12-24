"""
    Module to convert string datetime in to datetime object.
"""

from datetime import datetime
import time

dt = datetime.now()
dt_str = "12/06/2021 09:15:32"
# String to datetime object
print("get datetime",datetime.strptime(dt_str, "%d/%m/%Y %H:%M:%S"))

# Convert into datetime object and get only date
print("get only date:",datetime.strptime(dt_str, "%d/%m/%Y %H:%M:%S").date())

# Convert into datetime object and get only time
print("get only time:",datetime.strptime(dt_str, "%d/%m/%Y %H:%M:%S").time())

# Convert into time object with using time module
print("using time module: ",time.strptime("23:09:20", "%H:%M:%S"))

# Convert utc offset to date
print("convert into timestramp",datetime.strptime(dt_str, "%d/%m/%Y %H:%M:%S").timestamp())