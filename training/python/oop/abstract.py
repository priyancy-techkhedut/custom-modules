from abc import ABC, abstractmethod

class Payment(ABC):
    @abstractmethod
    def process_payment(self, amount):
        pass  # No code here, just a rule!

class CreditCard(Payment):
    def process_payment(self, amount):
        print(f"Processing ${amount} via Credit Card.")

class Crypto(Payment):
    def process_payment(self, amount):
        print(f"Processing ${amount} via Bitcoin.")

obj = CreditCard()
obj.process_payment(100)