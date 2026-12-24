"""
    Module for converting current local time to UTC.
"""

from datetime import datetime
import pytz

local_time = datetime.now(pytz.timezone('Asia/Kolkata'))

# Scenario: Taking a local Indian time and converting to UTC for Odoo

print(local_time)
utc_time = local_time.astimezone(pytz.utc)
print(utc_time)

