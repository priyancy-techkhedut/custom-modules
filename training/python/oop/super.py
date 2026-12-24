"""
    Module to inherit method from parent class and if user not provide capacity
    of vehicle then default is 50.
"""

class Vehicle:
    """ Represents vehicle class """
    def __init__(self, name, max_speed, mileage):
        # Initialise with basic attribute like name, speed, mileage
        self.name = name
        self.max_speed = max_speed
        self.mileage = mileage

    def seating_capacity(self, capacity):
        # Return seating capacity with default capacity is 50
        return f"The seating capacity of a {self.name} is {capacity} passengers"

class Bus(Vehicle):
    # Specific type of vehicle which is child class of vehicle
    def seating_capacity(self, capacity=50):
        # Inherit seating_capacity() method from parent class
        return f"The bus capacity of a {self.name} is {capacity} passengers"

b = Bus(name="maruti", max_speed=100, mileage=1000)
print(b.seating_capacity(67))



# Exercise -4

class Vehicle:
    color = "black"
    def __init__(self, name, max_speed, mileage):
        self.name = name
        self.max_speed = max_speed
        self.mileage = mileage

class Bus(Vehicle):
    def show(self):
        super().__init__("city bus", 120, 50)
        print(self.name, self.max_speed, self.mileage, Vehicle.color)
        print(3.14 * self.max_speed)

class Car(Vehicle):
    def show(self):
        super().__init__("creta", 150, 80)
        print(self.name, self.max_speed, self.mileage, Vehicle.color)


b = Bus("city bus", 120, 50)
b.show()

c = Car("creta", 150, 80)
c.show()


# Exercise - 10

class Shape:
    def __init__(self, a):
        self.a = a

class Circle(Shape):
    def area(self):
        super().__init__(50)
        print(self.a * 3.14 ** 2)

class Square(Shape):
    def area(self):
        super().__init__(50)
        print(self.a * self.a)

s = Square(50)
s.area()

c = Circle(50)
c.area()