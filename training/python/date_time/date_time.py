""" module to explain concept of datetime module."""



from datetime import date
from datetime import datetime
from datetime import time

# Get date and time
print(datetime.today())
print(datetime.now())

# Get date
print(date.today())

# Get time
now = datetime.now()
formate_date = now.strftime("foramteed : %d/%m/%y %h:%m:%s")
print(formate_date)

# Create time
t = time(2, 53,6,3400)
print("Current time is:", t)
print("access items: ", t.hour, t.minute, t.second, t.microsecond)

# Create datetime object
dt = datetime(year=2021, month=6, day=17, hour=13, minute=47, second=34)
print("Datetime is:", dt)
formate_date = dt.strftime("foramteed : %d/%m/%Y %H:%M:%S")
print(formate_date)
