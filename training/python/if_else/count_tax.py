"""Calculate income tax for a given income based on these rules:

    First $10,000: 0% tax
    Next $10,000: 10% tax
    Remaining income: 20% tax
"""

income = int(input("Enter your income:"))
tax = 0

# If income is less than 10000 then there is no tax
if income <= 10000:
    print("No tax..!!")
else:
    # No tax for first 10000 income
    first = income - 10000

    # If income is greater than 10000
    if first > 10000:
        second = first - 10000
        # Remaining income is greater than zero
        if second > 0:
            # Count tax on remaining income
            tax = (second * 20) / 100
            tax = tax + 1000
    # If remaining amount is less than 10000
    else:
        tax = (first * 10) / 100
print("Based on your income tax is :", tax)
