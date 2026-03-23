"""
models.py - Data models for Contact Management Application
Uses dataclasses to represent Contact and PhoneNumber entities.
"""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


@dataclass
class PhoneNumber:
    """Represents a phone number associated with a contact."""
    phone_number: str
    id: Optional[int] = None
    contact_id: Optional[int] = None

    def __str__(self):
        return self.phone_number


@dataclass
class Contact:
    """Represents a contact entry in the address book."""
    name: str
    email: str = ""
    company: str = ""
    address: str = ""
    notes: str = ""
    image_path: str = ""
    is_favorite: int = 0
    id: Optional[int] = None
    created_at: Optional[str] = None
    phone_numbers: List[PhoneNumber] = field(default_factory=list)

    def get_primary_phone(self) -> str:
        """Returns the first phone number or empty string."""
        if self.phone_numbers:
            return self.phone_numbers[0].phone_number
        return ""

    def get_all_phones(self) -> str:
        """Returns all phone numbers joined by comma."""
        return ", ".join(p.phone_number for p in self.phone_numbers)

    def __str__(self):
        return f"Contact(name={self.name}, email={self.email}, company={self.company})"
