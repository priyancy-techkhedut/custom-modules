""""
Module to count total amount which get to owner of shoose company.
Here calculate price of shoose according to their sizes.
Total amount is calculated according to total customer who purchase shoose.
"""


number = int(input("Enter a number of shoose: "))
sizes = input("Enter size of shoose: ").split()
customers_no = int(input("Enter number of customers: "))

price = { }
summ =0

for i in range(customers_no):
    s = int(input("Enter a number of size: "))
    p = int(input("Enter a number of price : "))
    i = s
    price[i] = p

for i in price.values():
    summ = i + summ

print("total amout to pay: ", summ)