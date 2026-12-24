"""
    Module to inherit method from Vehicle class.if vehicle is bus then count
    total fare is 10% extra of fare amount.
    (total fare = fare amount + 10% of fare amount)
"""""

class Vehicle:
    # Vehicle is base class which initialize property and count basic fare
    def __init__(self, name, mileage, capacity):
        # Initialize property of vehicle
        self.name = name
        self.mileage = mileage
        self.capacity = capacity

    # Count basic fare amount
    def fare(self):
        """fare charge for any vehicle is its seating capacity
           multiplied by 100 (seating capacity * 100).
        """""
        return self.capacity * 100

class Bus(Vehicle):
    def fare(self):
        a = super().fare()
        a += (a * 10) / 100
        return a


School_bus = Bus("School Volvo", 12, 50)
b = School_bus.fare()
print(b)


"""  
    another way
    basic_fare = School_bus.fare()
    basic_fare += (basic_fare * 10) / 100
    print("Total fare:",basic_fare)
"""