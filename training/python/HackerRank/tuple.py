
students = [("Emil", 25), ("Tobias", 22), ("Linus", 28)]
sorted_students = sorted(students, key=lambda x: x[1])
print(sorted_students)

def my_generator():
    yield 1
    yield 2


# Using it:
gen = my_generator()
print(next(gen)) # 1
print(next(gen)) # 2

# List Comprehension (Stores everything in RAM)
my_list = [x**2 for x in range(10)]
print(my_list)

def moved(n):
    while n > 0:
        n = n - 1
        yield n


for i in moved(5):
    print(i)

def large_sequence(n):
  for i in range(n):
    yield i

# This doesn't create a million numbers in memory
gen = large_sequence(1000000)
print(next(gen))
print(next(gen))
print(next(gen))