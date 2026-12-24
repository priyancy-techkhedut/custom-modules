"""
Module is for example of generator.
Yield statement is freeze after one value is returned.
"""""

# Reverse string using Generator function
def str_rev(n):
    length = len(n)
    for i in range(length - 1, -1, -1):
        yield n[i]

# Using the generator:
string = "priyancy"
result = str_rev(string)
print("Reverse string :", end = "")
for i in result:
    print( i, end=" ")
print()


# Fibonaci series using generator
def fibonaci(n):
    a,b = 0,1
    for i in range(n):
        yield a
        a, b = b, a+b

result = fibonaci(10)
print("Fibonacci sequence:", end=" ")
for i in result:
    print(i, end=" ")
for i in result:
    print(i, end=" ")
