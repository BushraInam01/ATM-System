"""
======================================================================
 ATM SYSTEM  —  Class-Based OOP Assignment
======================================================================
Demonstrates: Encapsulation, Inheritance, Abstraction, Polymorphism,
Constructors, Class Relationships (Bank -> Customer -> Account -> Card),
custom exceptions, and real-world ATM/banking business logic.

Run it with:  python3 atm_system.py
======================================================================
"""

from abc import ABC, abstractmethod
from datetime import datetime, date
from itertools import count


# ======================================================================
# 1. CUSTOM EXCEPTIONS
# ======================================================================
class InvalidPINError(Exception):
    """Raised when an entered PIN is wrong or malformed."""


class CardBlockedError(Exception):
    """Raised when a card has been blocked (3 failed PIN attempts)."""


class InsufficientBalanceError(Exception):
    """Raised when an account does not have enough funds for an operation."""


class InsufficientATMFundsError(Exception):
    """Raised when the ATM machine itself does not have enough cash/notes."""


class InvalidAmountError(Exception):
    """Raised for zero/negative amounts or amounts that break business rules."""


class AccountInactiveError(Exception):
    """Raised when a transaction is attempted on a blocked/inactive account."""


class DailyLimitExceededError(Exception):
    """Raised when a withdrawal/transfer would exceed the daily limit."""


class InvalidAccountError(Exception):
    """Raised when an account/card/customer cannot be found or is invalid."""


# ======================================================================
# 2. TRANSACTION HIERARCHY  (Abstraction + Inheritance + Polymorphism)
# ======================================================================
class Transaction(ABC):
    """Abstract base class for every kind of transaction."""

    _id_counter = count(1001)          # shared, auto-incrementing TXN ids

    def __init__(self, account, amount, fee=0):
        self.transaction_id = f"TXN-{next(Transaction._id_counter)}"
        self.amount = amount
        self.fee = fee
        self.timestamp = datetime.now()
        self.account = account
        self.status = "PENDING"

    @abstractmethod
    def execute(self):
        """Each subclass defines how it actually moves money."""
        raise NotImplementedError

    def _mark_success(self):
        self.status = "SUCCESS"

    def label(self):
        return self.__class__.__name__.replace("Transaction", "").upper()

    def __str__(self):
        d = self.timestamp.strftime("%d-%b")
        sign = "+" if self.amount >= 0 else ""
        return f"{d:<8}{self.label():<12}{sign}{self.amount:,.0f}"


class DepositTransaction(Transaction):
    def execute(self):
        self.account._credit(self.amount)
        self._mark_success()
        self.account._add_transaction(self)


class WithdrawalTransaction(Transaction):
    def execute(self):
        total_out = self.amount + self.fee
        self.account._debit(total_out)
        self.amount = -abs(self.amount)          # store as negative for statements
        self._mark_success()
        self.account._add_transaction(self)


class TransferTransaction(Transaction):
    """direction = 'DEBIT' (sender's copy) or 'CREDIT' (receiver's copy)."""

    def __init__(self, account, amount, counterpart_account, direction, fee=0):
        super().__init__(account, amount, fee)
        self.counterpart_account = counterpart_account
        self.direction = direction

    def execute(self):
        if self.direction == "DEBIT":
            self.account._debit(self.amount + self.fee)
            self.amount = -abs(self.amount)
        else:
            self.account._credit(self.amount)
        self._mark_success()
        self.account._add_transaction(self)


# ======================================================================
# 3. ACCOUNT HIERARCHY  (Abstraction + Encapsulation + Polymorphism)
# ======================================================================
class Account(ABC):
    """
    Abstract base class holding everything common to every account type.
    Balance / PIN / status are 'protected' (single underscore) and are only
    ever changed through controlled methods -- never set directly from
    outside the class.
    """

    withdrawal_fee = 50
    transfer_fee = 100

    def __init__(self, account_number, holder, pin, initial_balance=0.0):
        self.account_number = account_number
        self.holder = holder                       # Customer object
        self._balance = float(initial_balance)
        self._pin = pin
        self._status = "ACTIVE"                     # ACTIVE | BLOCKED
        self._transaction_history = []
        self._daily_withdrawn = 0.0
        self._daily_transferred = 0.0
        self._last_reset_date = date.today()

    # ---------------- internal helpers (encapsulated) -----------------
    def _reset_daily_if_needed(self):
        today = date.today()
        if today != self._last_reset_date:
            self._daily_withdrawn = 0.0
            self._daily_transferred = 0.0
            self._last_reset_date = today

    def _credit(self, amount):
        self._balance += amount

    def _debit(self, amount):
        self._balance -= amount

    def _add_transaction(self, txn):
        self._transaction_history.append(txn)

    # ---------------- public, read-only style access -------------------
    def check_balance(self):
        return self._balance

    def is_active(self):
        return self._status == "ACTIVE"

    def block(self):
        self._status = "BLOCKED"

    def unblock(self):
        self._status = "ACTIVE"

    def verify_pin(self, pin):
        return self._pin == pin

    def change_pin(self, old_pin, new_pin):
        if not self.verify_pin(old_pin):
            raise InvalidPINError("Old PIN is incorrect.")
        if not (isinstance(new_pin, str) and new_pin.isdigit() and len(new_pin) == 4):
            raise InvalidPINError("New PIN must be exactly 4 digits.")
        self._pin = new_pin
        return True

    # ---------------- core banking operations ---------------------------
    def deposit(self, amount):
        if not self.is_active():
            raise AccountInactiveError("Account is blocked/inactive.")
        if amount <= 0:
            raise InvalidAmountError("Deposit amount must be positive.")
        txn = DepositTransaction(self, amount)
        txn.execute()
        return txn

    def withdraw(self, amount, charge_fee=False):
        self._reset_daily_if_needed()
        if not self.is_active():
            raise AccountInactiveError("Account is blocked/inactive.")
        if amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive.")

        per_txn_limit = self.calculate_withdrawal_limit()          # polymorphic
        if amount > per_txn_limit:
            raise InvalidAmountError(
                f"Amount exceeds per-transaction limit of Rs. {per_txn_limit:,.0f}"
            )
        if self._daily_withdrawn + amount > self.daily_withdrawal_limit:
            raise DailyLimitExceededError("Daily withdrawal limit exceeded.")

        fee = self.withdrawal_fee if charge_fee else 0
        if not self._can_withdraw(amount + fee):                  # polymorphic
            raise InsufficientBalanceError("Insufficient balance for this withdrawal.")

        txn = WithdrawalTransaction(self, amount, fee)
        txn.execute()
        self._daily_withdrawn += amount
        return txn

    def transfer(self, amount, receiver_account, charge_fee=False):
        self._reset_daily_if_needed()
        if not self.is_active() or not receiver_account.is_active():
            raise AccountInactiveError("Both accounts must be active.")
        if receiver_account.account_number == self.account_number:
            raise InvalidAccountError("Sender and receiver cannot be the same account.")
        if amount <= 0:
            raise InvalidAmountError("Transfer amount must be positive.")

        fee = self.transfer_fee if charge_fee else 0
        if not self._can_withdraw(amount + fee):
            raise InsufficientBalanceError("Insufficient balance for this transfer.")
        if self._daily_transferred + amount > self.daily_transfer_limit:
            raise DailyLimitExceededError("Daily transfer limit exceeded.")

        debit_txn = TransferTransaction(self, amount, receiver_account, "DEBIT", fee)
        debit_txn.execute()
        credit_txn = TransferTransaction(receiver_account, amount, self, "CREDIT")
        credit_txn.execute()
        self._daily_transferred += amount
        return debit_txn, credit_txn

    def mini_statement(self, n=5):
        return list(reversed(self._transaction_history[-n:]))

    # ---------------- abstract / subclass-defined behaviour -------------
    @abstractmethod
    def calculate_withdrawal_limit(self):
        """Per-transaction withdrawal ceiling -- differs by account type."""

    @abstractmethod
    def _can_withdraw(self, amount):
        """Whether `amount` can legally leave the account (min balance / overdraft)."""


class SavingsAccount(Account):
    MIN_BALANCE = 5000
    PER_TXN_LIMIT = 50000
    daily_withdrawal_limit = 100000
    daily_transfer_limit = 100000

    def calculate_withdrawal_limit(self):
        return self.PER_TXN_LIMIT

    def _can_withdraw(self, amount):
        return (self._balance - amount) >= self.MIN_BALANCE


class CurrentAccount(Account):
    OVERDRAFT_LIMIT = 50000
    PER_TXN_LIMIT = 75000
    daily_withdrawal_limit = 150000
    daily_transfer_limit = 150000

    def calculate_withdrawal_limit(self):
        return self.PER_TXN_LIMIT

    def _can_withdraw(self, amount):
        return (self._balance - amount) >= -self.OVERDRAFT_LIMIT


# ======================================================================
# 4. CARD
# ======================================================================
class Card:
    def __init__(self, card_number, pin, account):
        self.card_number = card_number
        self._pin = pin
        self.account = account
        self.status = "ACTIVE"          # ACTIVE | BLOCKED
        self.failed_attempts = 0

    def validate_pin(self, pin):
        if self.status == "BLOCKED":
            raise CardBlockedError("This card is BLOCKED. Please contact your bank.")
        if pin == self._pin:
            self.failed_attempts = 0
            return True
        self.failed_attempts += 1
        if self.failed_attempts >= 3:
            self.status = "BLOCKED"
            raise CardBlockedError("3 incorrect attempts. Card is now BLOCKED.")
        raise InvalidPINError(f"Incorrect PIN. Attempts left: {3 - self.failed_attempts}")


# ======================================================================
# 5. CUSTOMER
# ======================================================================
class Customer:
    def __init__(self, customer_id, name, contact):
        self.customer_id = customer_id
        self.name = name
        self.contact = contact
        self.accounts = []
        self.cards = []

    def add_account(self, account):
        self.accounts.append(account)

    def add_card(self, card):
        self.cards.append(card)


# ======================================================================
# 6. BANK  (registry / relationship hub)
# ======================================================================
class Bank:
    def __init__(self, name):
        self.name = name
        self.customers = {}
        self.accounts = {}
        self.cards = {}

    def add_customer(self, customer):
        self.customers[customer.customer_id] = customer

    def add_account(self, account):
        self.accounts[account.account_number] = account

    def add_card(self, card):
        self.cards[card.card_number] = card

    def get_card(self, card_number):
        card = self.cards.get(card_number)
        if card is None:
            raise InvalidAccountError("Card not recognized by this bank.")
        return card

    def get_account(self, account_number):
        account = self.accounts.get(account_number)
        if account is None:
            raise InvalidAccountError("Account not found.")
        return account


# ======================================================================
# 7. ATM  (cash management + session control)
# ======================================================================
class ATM:
    def __init__(self, bank, denominations=None):
        self.bank = bank
        self.cash = denominations or {500: 20, 1000: 30, 5000: 10}
        self.current_card = None
        self.current_account = None

    # ---------------- cash management ----------------
    def total_cash(self):
        return sum(note * qty for note, qty in self.cash.items())

    def _can_dispense(self, amount):
        remaining = int(amount)
        for note in sorted(self.cash.keys(), reverse=True):
            use = min(remaining // note, self.cash[note])
            remaining -= use * note
        return remaining == 0

    def _dispense(self, amount):
        remaining = int(amount)
        used = {}
        for note in sorted(self.cash.keys(), reverse=True):
            use = min(remaining // note, self.cash[note])
            if use:
                used[note] = int(use)
                remaining -= use * note
        for note, qty in used.items():
            self.cash[note] -= qty
        return used

    # ---------------- authentication ----------------
    def insert_card(self, card_number):
        card = self.bank.get_card(card_number)
        if card.status == "BLOCKED":
            raise CardBlockedError("This card is BLOCKED.")
        self.current_card = card
        return card

    def enter_pin(self, pin):
        if self.enter_pin_attempt(pin):
            self.current_account = self.current_card.account
            return True
        return False

    def enter_pin_attempt(self, pin):
        return self.current_card.validate_pin(pin)

    # ---------------- transactions ----------------
    def withdraw(self, amount):
        if amount % 100 != 0:
            raise InvalidAmountError("Amount must be in multiples of Rs. 100.")
        if amount < 500:
            raise InvalidAmountError("Minimum withdrawal amount is Rs. 500.")
        if amount > 50000:
            raise InvalidAmountError("Maximum withdrawal per transaction is Rs. 50,000.")
        if amount > self.total_cash():
            raise InsufficientATMFundsError("ATM has insufficient cash. Please try another amount.")
        if not self._can_dispense(amount):
            raise InsufficientATMFundsError(
                "ATM cannot dispense this amount with available notes. Please try another amount."
            )

        txn = self.current_account.withdraw(amount, charge_fee=True)
        notes = self._dispense(amount)
        return txn, notes

    def deposit(self, amount):
        return self.current_account.deposit(amount)

    def transfer(self, amount, receiver_account_number):
        receiver = self.bank.get_account(receiver_account_number)
        return self.current_account.transfer(amount, receiver, charge_fee=True)

    def change_pin(self, old_pin, new_pin):
        return self.current_account.change_pin(old_pin, new_pin)

    def mini_statement(self):
        return self.current_account.mini_statement()

    def exit_session(self):
        self.current_card = None
        self.current_account = None


# ======================================================================
# 8. DEMO DATA SETUP
# ======================================================================
def build_demo_bank():
    bank = Bank("OOP National Bank")

    Bushra = Customer("CUST-01", "Bushra Inam", "Bushra@example.com")
    bank.add_customer(Bushra)

    savings = SavingsAccount("10002345", Bushra, pin="1234", initial_balance=75000)
    current = CurrentAccount("20009988", Bushra, pin="4321", initial_balance=30000)
    Bushra.add_account(savings)
    Bushra.add_account(current)
    bank.add_account(savings)
    bank.add_account(current)

    card1 = Card("CARD-1001", pin="1234", account=savings)
    card2 = Card("CARD-1002", pin="4321", account=current)
    Bushra.add_card(card1)
    Bushra.add_card(card2)
    bank.add_card(card1)
    bank.add_card(card2)

    # A second customer so transfers have somewhere to go
    bob = Customer("CUST-02", "Bob Ali", "bob@example.com")
    bank.add_customer(bob)
    bob_savings = SavingsAccount("10007777", bob, pin="9999", initial_balance=15000)
    bob.add_account(bob_savings)
    bank.add_account(bob_savings)

    return bank


# ======================================================================
# 9. CONSOLE MENU (the actual "ATM" the user interacts with)
# ======================================================================
MENU = """
====== ATM ======
1. Check Balance
2. Deposit
3. Withdraw
4. Transfer Money
5. Change PIN
6. Mini Statement
7. Exit
"""


def run_session(atm):
    print(MENU)
    while True:
        choice = input("Choose an option (1-7): ").strip()

        try:
            if choice == "1":
                bal = atm.current_account.check_balance()
                print(f"\nCurrent Balance: Rs. {bal:,.2f}\n")

            elif choice == "2":
                amount = float(input("Enter deposit amount: Rs. "))
                txn = atm.deposit(amount)
                print(f"\nDeposit\n--------------------------------")
                print(f"Amount: Rs. {amount:,.0f}")
                print(f"Transaction ID: {txn.transaction_id}")
                print(f"New Balance: Rs. {atm.current_account.check_balance():,.2f}\n")

            elif choice == "3":
                amount = float(input("Enter withdrawal amount: Rs. "))
                txn, notes = atm.withdraw(amount)
                print(f"\nWithdrawal Successful  ({txn.transaction_id})")
                print("Dispensing:", ", ".join(f"{q}x{n}" for n, q in notes.items()))
                print(f"New Balance: Rs. {atm.current_account.check_balance():,.2f}\n")

            elif choice == "4":
                target = input("Enter receiver account number: ").strip()
                amount = float(input("Enter transfer amount: Rs. "))
                debit_txn, _ = atm.transfer(amount, target)
                print(f"\nTransfer Successful  ({debit_txn.transaction_id})")
                print(f"New Balance: Rs. {atm.current_account.check_balance():,.2f}\n")

            elif choice == "5":
                old = input("Enter current PIN: ").strip()
                new = input("Enter new 4-digit PIN: ").strip()
                atm.change_pin(old, new)
                print("\nPIN changed successfully.\n")

            elif choice == "6":
                print("\n========== MINI STATEMENT ==========")
                print(f"Account: {atm.current_account.account_number}")
                print(f"{'Date':<8}{'Type':<12}Amount")
                print("------------------------------------")
                for txn in atm.mini_statement():
                    print(txn)
                print(f"Current Balance: Rs. {atm.current_account.check_balance():,.2f}\n")

            elif choice == "7":
                print("\nThank you for using the ATM. Card ejected.")
                atm.exit_session()
                break

            else:
                print("\nInvalid option. Please choose 1-7.\n")

        except (InvalidPINError, InvalidAmountError, InsufficientBalanceError,
                InsufficientATMFundsError, AccountInactiveError,
                DailyLimitExceededError, InvalidAccountError, CardBlockedError) as e:
            print(f"\n[ERROR] {e}\n")


def main():
    bank = build_demo_bank()
    atm = ATM(bank)

    print("Insert Card")
    card_number = input("Enter card number (e.g. CARD-1001): ").strip()

    try:
        atm.insert_card(card_number)
    except (InvalidAccountError, CardBlockedError) as e:
        print(f"[ERROR] {e}")
        return

    authenticated = False
    for _ in range(3):
        pin = input("Enter PIN: ").strip()
        try:
            if atm.enter_pin(pin):
                authenticated = True
                break
        except CardBlockedError as e:
            print(f"[ERROR] {e}")
            return
        except InvalidPINError as e:
            print(f"[ERROR] {e}")

    if not authenticated:
        print("Authentication failed.")
        return

    print(f"\nWelcome, {atm.current_account.holder.name}!")
    run_session(atm)


if __name__ == "__main__":
    main()
