"""
models.py
=========
Domain model for the Restaurant Management System.

OOP design (this is the part you will be asked about in the defense):

    Person  (base class — anything that is a real person in the system)
      |
      +-- User (Person)            -> adds username / password / login / logout
      |     |
      |     +-- Admin (User)
      |     +-- Employee (User)
      |
      +-- Customer (Person)        -> NO login (requirement 4a says customers
                                      cannot log in), but still a Person so it
                                      shares id/name/phone/email.

Why this hierarchy?
  * Requirement 4a: "All Users can login and logout except customer."
    => login behaviour belongs on `User`, and `Customer` deliberately does
       NOT inherit from `User`, so it simply has no way to log in. The shared
       attributes (name, phone, email, id) live one level up in `Person`.
  * Requirement 4b: "Users can Update their Information except ID."
    => `update_info()` never touches `self.id`.

Every model knows how to serialise itself to a plain dict (`to_dict`) and to
rebuild itself from a dict (`from_dict`). The dicts are what gets written to
the JSON files by datastore.py.
"""

from __future__ import annotations

import datetime
import uuid


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def now_iso() -> str:
    """Current timestamp as a readable ISO string (no microseconds)."""
    return datetime.datetime.now().isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    """A short, human-readable unique id, e.g. 'EMP-3f9a2c11'."""
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


# --------------------------------------------------------------------------- #
# Person  (base of everyone)
# --------------------------------------------------------------------------- #
class Person:
    """Base class shared by Admin, Employee and Customer."""

    id_prefix = "PER"

    def __init__(self, name: str, phone: str = "", email: str = "", id: str | None = None):
        self.id = id or new_id(self.id_prefix)
        self.name = name
        self.phone = phone
        self.email = email

    # Requirement 4b: information can be updated, but never the ID.
    def update_info(self, name: str | None = None, phone: str | None = None,
                    email: str | None = None) -> None:
        if name is not None:
            self.name = name
        if phone is not None:
            self.phone = phone
        if email is not None:
            self.email = email

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
        }


# --------------------------------------------------------------------------- #
# User  (anyone who can log in)
# --------------------------------------------------------------------------- #
class User(Person):
    """A Person who has credentials and can log in / out."""

    role = "user"

    def __init__(self, name: str, username: str, password: str,
                 phone: str = "", email: str = "", id: str | None = None):
        super().__init__(name, phone, email, id)
        self.username = username
        self.password = password          # NOTE: plain text for academic simplicity
        self._logged_in = False           # runtime only, not persisted

    # --- authentication ----------------------------------------------------- #
    def check_password(self, password: str) -> bool:
        return self.password == password

    def login(self, username: str, password: str) -> bool:
        if self.username == username and self.check_password(password):
            self._logged_in = True
            return True
        return False

    def logout(self) -> None:
        self._logged_in = False

    @property
    def is_logged_in(self) -> bool:
        return self._logged_in

    # Requirement 1a: admin can change username AND password.
    def change_credentials(self, username: str | None = None,
                           password: str | None = None) -> None:
        if username:
            self.username = username
        if password:
            self.password = password

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "username": self.username,
            "password": self.password,
            "role": self.role,
        })
        return d


class Admin(User):
    role = "admin"
    id_prefix = "ADM"

    @classmethod
    def from_dict(cls, d: dict) -> "Admin":
        return cls(
            name=d["name"], username=d["username"], password=d["password"],
            phone=d.get("phone", ""), email=d.get("email", ""), id=d["id"],
        )


class Employee(User):
    role = "employee"
    id_prefix = "EMP"

    def __init__(self, name: str, username: str, password: str,
                 phone: str = "", email: str = "", position: str = "Waiter",
                 salary: float = 0.0, id: str | None = None):
        super().__init__(name, username, password, phone, email, id)
        self.position = position
        self.salary = float(salary)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({"position": self.position, "salary": self.salary})
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Employee":
        return cls(
            name=d["name"], username=d["username"], password=d["password"],
            phone=d.get("phone", ""), email=d.get("email", ""),
            position=d.get("position", "Waiter"), salary=d.get("salary", 0.0),
            id=d["id"],
        )


# Map a stored "role" back to the right class when loading users.json
USER_CLASSES = {"admin": Admin, "employee": Employee}


def user_from_dict(d: dict) -> User:
    cls = USER_CLASSES.get(d.get("role"), Employee)
    return cls.from_dict(d)


# --------------------------------------------------------------------------- #
# Customer  (a Person, but NOT a User — cannot log in, req 4a)
# --------------------------------------------------------------------------- #
class Customer(Person):
    id_prefix = "CUS"

    def __init__(self, name: str, phone: str = "", email: str = "",
                 id: str | None = None):
        super().__init__(name, phone, email, id)
        # Requirement 3a: programs the customer is enrolled in.
        self.enrolled_programs: list[str] = []      # e.g. ["loyalty", "rewards"]
        # Requirement 3b: everything saved to the customer profile.
        self.order_ids: list[str] = []
        self.bill_ids: list[str] = []
        # Requirement 3c: gifts and offers saved to the profile.
        self.gifts: list[dict] = []                 # [{name, reason, date}]
        self.received_offer_ids: list[str] = []
        # loyalty bookkeeping
        self.total_spent: float = 0.0
        self.loyalty_points: int = 0
        self.awarded_tiers: list[float] = []        # thresholds already gifted

    def enroll(self, program: str) -> bool:
        program = program.lower()
        if program not in self.enrolled_programs:
            self.enrolled_programs.append(program)
            return True
        return False

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "enrolled_programs": self.enrolled_programs,
            "order_ids": self.order_ids,
            "bill_ids": self.bill_ids,
            "gifts": self.gifts,
            "received_offer_ids": self.received_offer_ids,
            "total_spent": self.total_spent,
            "loyalty_points": self.loyalty_points,
            "awarded_tiers": self.awarded_tiers,
        })
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Customer":
        c = cls(name=d["name"], phone=d.get("phone", ""),
                email=d.get("email", ""), id=d["id"])
        c.enrolled_programs = d.get("enrolled_programs", [])
        c.order_ids = d.get("order_ids", [])
        c.bill_ids = d.get("bill_ids", [])
        c.gifts = d.get("gifts", [])
        c.received_offer_ids = d.get("received_offer_ids", [])
        c.total_spent = d.get("total_spent", 0.0)
        c.loyalty_points = d.get("loyalty_points", 0)
        c.awarded_tiers = d.get("awarded_tiers", [])
        return c


# --------------------------------------------------------------------------- #
# Meal
# --------------------------------------------------------------------------- #
class Meal:
    id_prefix = "MEAL"

    def __init__(self, name: str, price: float, category: str = "Main",
                 description: str = "", available: bool = True,
                 id: str | None = None):
        self.id = id or new_id(self.id_prefix)
        self.name = name
        self.price = float(price)
        self.category = category
        self.description = description
        self.available = bool(available)

    def to_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "price": self.price,
            "category": self.category, "description": self.description,
            "available": self.available,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Meal":
        return cls(name=d["name"], price=d["price"],
                   category=d.get("category", "Main"),
                   description=d.get("description", ""),
                   available=d.get("available", True), id=d["id"])


# --------------------------------------------------------------------------- #
# Order + OrderItem
# --------------------------------------------------------------------------- #
class OrderItem:
    """A single line in an order: a meal + quantity (price captured at order time)."""

    def __init__(self, meal_id: str, meal_name: str, unit_price: float, quantity: int):
        self.meal_id = meal_id
        self.meal_name = meal_name
        self.unit_price = float(unit_price)
        self.quantity = int(quantity)

    @property
    def subtotal(self) -> float:
        return self.unit_price * self.quantity

    def to_dict(self) -> dict:
        return {
            "meal_id": self.meal_id, "meal_name": self.meal_name,
            "unit_price": self.unit_price, "quantity": self.quantity,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "OrderItem":
        return cls(d["meal_id"], d["meal_name"], d["unit_price"], d["quantity"])


class Order:
    id_prefix = "ORD"
    PENDING, COMPLETED, CANCELLED = "pending", "completed", "cancelled"

    def __init__(self, customer_id: str, employee_id: str,
                 items: list[OrderItem] | None = None, status: str = PENDING,
                 created_at: str | None = None, id: str | None = None):
        self.id = id or new_id(self.id_prefix)
        self.customer_id = customer_id
        self.employee_id = employee_id
        self.items = items or []
        self.status = status
        self.created_at = created_at or now_iso()

    @property
    def total(self) -> float:
        return sum(item.subtotal for item in self.items)

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    def to_dict(self) -> dict:
        return {
            "id": self.id, "customer_id": self.customer_id,
            "employee_id": self.employee_id,
            "items": [i.to_dict() for i in self.items],
            "status": self.status, "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Order":
        return cls(
            customer_id=d["customer_id"], employee_id=d["employee_id"],
            items=[OrderItem.from_dict(i) for i in d.get("items", [])],
            status=d.get("status", cls.PENDING),
            created_at=d.get("created_at"), id=d["id"],
        )


# --------------------------------------------------------------------------- #
# Bill
# --------------------------------------------------------------------------- #
class Bill:
    id_prefix = "BILL"

    def __init__(self, order_id: str, customer_id: str, subtotal: float,
                 discount: float = 0.0, paid: bool = False,
                 offer_id: str | None = None, created_at: str | None = None,
                 id: str | None = None):
        self.id = id or new_id(self.id_prefix)
        self.order_id = order_id
        self.customer_id = customer_id
        self.subtotal = float(subtotal)
        self.discount = float(discount)
        self.paid = bool(paid)
        self.offer_id = offer_id
        self.created_at = created_at or now_iso()

    @property
    def total(self) -> float:
        return max(0.0, self.subtotal - self.discount)

    def to_dict(self) -> dict:
        return {
            "id": self.id, "order_id": self.order_id,
            "customer_id": self.customer_id, "subtotal": self.subtotal,
            "discount": self.discount, "paid": self.paid,
            "offer_id": self.offer_id, "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Bill":
        return cls(
            order_id=d["order_id"], customer_id=d["customer_id"],
            subtotal=d["subtotal"], discount=d.get("discount", 0.0),
            paid=d.get("paid", False), offer_id=d.get("offer_id"),
            created_at=d.get("created_at"), id=d["id"],
        )


# --------------------------------------------------------------------------- #
# Offer  (marketing / loyalty / reward) -- requirement 1e
# --------------------------------------------------------------------------- #
class Offer:
    id_prefix = "OFF"
    MARKETING, LOYALTY, REWARD = "marketing", "loyalty", "reward"

    def __init__(self, title: str, description: str = "",
                 discount_percent: float = 0.0, offer_type: str = MARKETING,
                 active: bool = True, created_at: str | None = None,
                 id: str | None = None):
        self.id = id or new_id(self.id_prefix)
        self.title = title
        self.description = description
        self.discount_percent = float(discount_percent)
        self.offer_type = offer_type
        self.active = bool(active)
        self.created_at = created_at or now_iso()

    def to_dict(self) -> dict:
        return {
            "id": self.id, "title": self.title, "description": self.description,
            "discount_percent": self.discount_percent,
            "offer_type": self.offer_type, "active": self.active,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Offer":
        return cls(
            title=d["title"], description=d.get("description", ""),
            discount_percent=d.get("discount_percent", 0.0),
            offer_type=d.get("offer_type", cls.MARKETING),
            active=d.get("active", True), created_at=d.get("created_at"),
            id=d["id"],
        )


# --------------------------------------------------------------------------- #
# Notification  -- requirements 2d / 2e
# --------------------------------------------------------------------------- #
class Notification:
    id_prefix = "NOT"

    def __init__(self, recipient_id: str, recipient_role: str, message: str,
                 read: bool = False, created_at: str | None = None,
                 id: str | None = None):
        self.id = id or new_id(self.id_prefix)
        self.recipient_id = recipient_id      # employee id or customer id
        self.recipient_role = recipient_role  # "employee" | "customer"
        self.message = message
        self.read = bool(read)
        self.created_at = created_at or now_iso()

    def to_dict(self) -> dict:
        return {
            "id": self.id, "recipient_id": self.recipient_id,
            "recipient_role": self.recipient_role, "message": self.message,
            "read": self.read, "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Notification":
        return cls(
            recipient_id=d["recipient_id"], recipient_role=d["recipient_role"],
            message=d["message"], read=d.get("read", False),
            created_at=d.get("created_at"), id=d["id"],
        )
