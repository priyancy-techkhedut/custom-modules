"""
    Module to convert timestramp into datetime object.
"""

from datetime import datetime

date_obj = datetime.fromtimestamp(123636366)

print(date_obj.strftime("%Y-%m-%d %H:%M:%S"))