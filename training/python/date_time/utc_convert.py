"""
    Module to convert UTC timezone to local timezone.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

# Start with the Current UTC time
utc_now = datetime.now(ZoneInfo("UTC"))

utc = datetime.now(ZoneInfo("Asia/Tokyo"))
print(utc.strftime('%A, %B %d, %Y  %H:%M:%S'))

# Convert to specific cities
india_time = utc_now.astimezone(ZoneInfo("Asia/Kolkata"))
ny_time = utc_now.astimezone(ZoneInfo("America/New_York"))
tokyo_time = utc_now.astimezone(ZoneInfo("Asia/Tokyo"))

print(f"UTC:    {utc_now.strftime('%H:%M')}")
print(f"India:  {india_time.strftime('%H:%M')}")
print(f"NY:     {ny_time.strftime('%H:%M')}")
print(f"Tokyo:  {tokyo_time.strftime('%H:%M')}")


# Method - 2
import pytz

# US/Central timezone datetime (aware)
aware_tokyo_time = datetime.now(pytz.timezone('Asia/Tokyo'))
print('DateTime', aware_tokyo_time)

# Get time (naive)
unaware = datetime.now()
print('Timezone naive:', unaware)