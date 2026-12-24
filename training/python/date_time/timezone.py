"""
    Module to create get utc timezone of specific country
"""
from datetime import datetime
import pytz

# Get current utc time
print(datetime.now(pytz.utc))

# Get current utc time of specific country
print(datetime.now(pytz.timezone('US/Eastern')))
print(datetime.now(pytz.timezone('Asia/Kolkata')))