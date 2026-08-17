# 🏧 ATM System — Class-Based OOP Project

A console-based ATM & Banking System built in Python to demonstrate core
**Object-Oriented Programming** concepts: Encapsulation, Inheritance,
Abstraction, and Polymorphism.

---

## 📌 Overview

This project simulates a real-world ATM workflow — card insertion, PIN
authentication, deposits, withdrawals, transfers, mini statements, and ATM
cash-note dispensing — using a clean class hierarchy and custom exception
handling.

```
Insert Card → Enter PIN → Validate Card → Validate PIN → ATM Menu
```

---

## ⚙️ Features

- 🔐 PIN authentication with a **3-attempt lockout** (card auto-blocks after 3 wrong PINs)
- 💰 Deposit, Withdraw, Transfer, Change PIN, Mini Statement, Check Balance
- 🏦 Two account types with **different business rules**: `SavingsAccount` & `CurrentAccount`
- 💵 Real ATM **cash/denomination logic** — checks if the requested amount can actually be dispensed with available notes
- 📊 Daily withdrawal/transfer limits that **auto-reset** on a new day
- 💸 Transaction fees (withdrawal & transfer)
- ⚠️ Custom, specific exceptions instead of generic error handling
- 🧾 Auto-generated Transaction IDs and timestamps

---

## 🧱 Class Structure

```
Transaction (abstract)
 ├── DepositTransaction
 ├── WithdrawalTransaction
 └── TransferTransaction

Account (abstract)
 ├── SavingsAccount
 └── CurrentAccount

Card
Customer
Bank
ATM
```

| Class | Responsibility |
|---|---|
| `Transaction` | Abstract base defining what every transaction needs (id, amount, timestamp, status) |
| `DepositTransaction` / `WithdrawalTransaction` / `TransferTransaction` | Concrete transaction types, each with its own `execute()` logic |
| `Account` | Abstract base with shared logic: deposit, withdraw, transfer, change PIN, mini statement |
| `SavingsAccount` | Min balance ₹5,000, ₹50,000 per-transaction withdrawal limit |
| `CurrentAccount` | ₹50,000 overdraft allowed, ₹75,000 per-transaction withdrawal limit |
| `Card` | Holds PIN validation and block/unblock logic (3-strike rule) |
| `Customer` | Owns one or more accounts and cards |
| `Bank` | Central registry linking customers, accounts, and cards |
| `ATM` | Handles the session (card → PIN → menu) and physical cash dispensing |

---

## 🧠 OOP Pillars — Where & Why

### 🔒 Encapsulation
`Account._balance`, `Account._pin`, and `Account._status` are protected
attributes. They can **only** be changed through controlled methods —
`deposit()`, `withdraw()`, `transfer()`, `change_pin()` — never set directly.

```python
account._balance = -50000   # ❌ not allowed / not how it's done
account.deposit(5000)       # ✅ correct way
```

### 🧩 Abstraction
`Account` and `Transaction` are both **abstract classes** (`ABC`), with
abstract methods (`calculate_withdrawal_limit()`, `_can_withdraw()`,
`execute()`). You can't create an `Account()` or `Transaction()` directly —
only their concrete subclasses. Users only interact with simple methods
like `withdraw()`; the internal validation logic stays hidden.

### 🧬 Inheritance
- `SavingsAccount` and `CurrentAccount` inherit shared logic from `Account`
- `DepositTransaction`, `WithdrawalTransaction`, `TransferTransaction`
  inherit from `Transaction`

### 🔄 Polymorphism
The same method call behaves differently depending on the object type:

```python
savings.calculate_withdrawal_limit()   # → 50,000
current.calculate_withdrawal_limit()   # → 75,000
```

Same applies to `_can_withdraw()` (minimum balance vs. overdraft check) and
`Transaction.execute()` (credit vs. debit vs. dual debit/credit for transfers).

---

## 🚨 Custom Exceptions

| Exception | Raised When |
|---|---|
| `InvalidPINError` | Wrong PIN entered / invalid new PIN format |
| `CardBlockedError` | Card blocked after 3 failed attempts |
| `InsufficientBalanceError` | Not enough balance for withdrawal/transfer |
| `InsufficientATMFundsError` | ATM doesn't have enough cash or matching notes |
| `InvalidAmountError` | Amount is zero, negative, or breaks a limit rule |
| `AccountInactiveError` | Transaction attempted on a blocked account |
| `DailyLimitExceededError` | Daily withdrawal/transfer limit exceeded |
| `InvalidAccountError` | Account/card/customer not found |

---

## ▶️ How to Run

```bash
python3 atm_system.py
```

Demo accounts are pre-loaded so you can test immediately:

| Card Number | PIN | Account Type | Starting Balance |
|---|---|---|---|
| `CARD-1001` | `1234` | Savings (`10002345`) | ₹75,000 |
| `CARD-1002` | `4321` | Current (`20009988`) | ₹30,000 |

There's also a second customer's savings account (`10007777`) to test
transfers against.

---

## 🖥️ Sample Output

```
Deposit
--------------------------------
Amount: Rs. 20,000
Transaction ID: TXN-1001
New Balance: Rs. 95,000

========== MINI STATEMENT ==========
Account: 10002345
Date    Type        Amount
------------------------------------
17-Aug  WITHDRAWAL  -7,500
17-Aug  DEPOSIT     +20,000
Current Balance: Rs. 87,450.00
```

---

## 📂 Project Structure

```
.
├── atm_system.py     # Full implementation (all classes + console menu)
└── README.md         # This file
```

> This project is intentionally kept as a **single file** for simplicity,
> since it's a class assignment. It can easily be split into modules
> (`account.py`, `card.py`, `bank.py`, `atm.py`, `transaction.py`,
> `exceptions.py`, `main.py`) for a larger, package-style structure.

---

## 🚀 Possible Extensions

- Multiple cards per customer
- Multiple accounts selectable in one ATM session
- Persistent storage (file/database) instead of in-memory objects
- Interest calculation for savings accounts
- Admin/bank-staff interface for unblocking cards

---

## 👤 Author

Built as an OOP practice assignment covering encapsulation, inheritance,
abstraction, polymorphism, and real-world banking business logic.
