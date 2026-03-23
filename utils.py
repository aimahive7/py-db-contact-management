"""
utils.py - Utility functions for Contact Management Application.
Handles validation, CSV import/export, and backup operations.
"""

import re
import csv
import os
import shutil
from datetime import datetime
from typing import List, Tuple, Optional
from models import Contact, PhoneNumber


# ─── Validation ────────────────────────────────────────────────────

def validate_email(email: str) -> bool:
    """Validate email format using regex. Returns True if valid or empty."""
    if not email:
        return True  # Email is optional
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone: str) -> bool:
    """Validate phone number format. Allows digits, spaces, dashes, parens, plus."""
    if not phone:
        return False
    pattern = r'^[\d\s\-\+\(\)]{7,20}$'
    return bool(re.match(pattern, phone.strip()))


def validate_name(name: str) -> bool:
    """Validate that name is not empty."""
    return bool(name and name.strip())


# ─── CSV Export ────────────────────────────────────────────────────

def export_to_csv(contacts: List[Contact], filepath: str) -> Tuple[bool, str]:
    """
    Export contacts to a CSV file.
    Returns (success, message).
    """
    try:
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'Name', 'Email', 'Company', 'Address', 'Notes',
                'Phone Numbers', 'Favorite'
            ])
            for contact in contacts:
                phones = "; ".join(p.phone_number for p in contact.phone_numbers)
                writer.writerow([
                    contact.name, contact.email, contact.company,
                    contact.address, contact.notes, phones,
                    'Yes' if contact.is_favorite else 'No'
                ])
        return True, f"Successfully exported {len(contacts)} contacts."
    except Exception as e:
        return False, f"Export failed: {str(e)}"


# ─── CSV Import ────────────────────────────────────────────────────

def import_from_csv(filepath: str) -> Tuple[List[Contact], List[str]]:
    """
    Import contacts from a CSV file.
    Returns (list_of_contacts, list_of_errors).
    Expected columns: Name, Email, Company, Address, Notes, Phone Numbers, Favorite
    """
    contacts = []
    errors = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):  # start=2 because row 1 is header
                name = row.get('Name', '').strip()
                if not validate_name(name):
                    errors.append(f"Row {i}: Missing or invalid name.")
                    continue

                email = row.get('Email', '').strip()
                if email and not validate_email(email):
                    errors.append(f"Row {i}: Invalid email '{email}'. Skipped.")
                    continue

                # Parse phone numbers (semicolon-separated)
                phone_str = row.get('Phone Numbers', '').strip()
                phone_numbers = []
                if phone_str:
                    for p in phone_str.split(';'):
                        p = p.strip()
                        if p and validate_phone(p):
                            phone_numbers.append(PhoneNumber(phone_number=p))
                        elif p:
                            errors.append(f"Row {i}: Invalid phone '{p}'. Skipped this number.")

                is_fav = 1 if row.get('Favorite', '').strip().lower() in ('yes', '1', 'true') else 0

                contact = Contact(
                    name=name,
                    email=email,
                    company=row.get('Company', '').strip(),
                    address=row.get('Address', '').strip(),
                    notes=row.get('Notes', '').strip(),
                    is_favorite=is_fav,
                    phone_numbers=phone_numbers,
                )
                contacts.append(contact)
    except FileNotFoundError:
        errors.append(f"File not found: {filepath}")
    except Exception as e:
        errors.append(f"Import error: {str(e)}")

    return contacts, errors


# ─── Backup & Restore ─────────────────────────────────────────────

def create_backup_filename() -> str:
    """Generate a timestamped backup filename."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"contacts_backup_{timestamp}.db"


# ─── Sample Data ───────────────────────────────────────────────────

SAMPLE_CONTACTS = [
    Contact(
        name="Alice Johnson", email="alice.johnson@email.com",
        company="TechCorp", address="123 Main St, New York, NY 10001",
        notes="Met at conference 2025", is_favorite=1,
        phone_numbers=[PhoneNumber(phone_number="+1-212-555-0101"), PhoneNumber(phone_number="+1-212-555-0102")]
    ),
    Contact(
        name="Bob Smith", email="bob.smith@company.com",
        company="DataFlow Inc", address="456 Oak Ave, San Francisco, CA 94102",
        notes="Project lead for Q3", is_favorite=0,
        phone_numbers=[PhoneNumber(phone_number="+1-415-555-0201")]
    ),
    Contact(
        name="Carol Williams", email="carol.w@startup.io",
        company="StartupHub", address="789 Pine Rd, Austin, TX 73301",
        notes="Co-founder, great networker", is_favorite=1,
        phone_numbers=[PhoneNumber(phone_number="+1-512-555-0301"), PhoneNumber(phone_number="+1-512-555-0302")]
    ),
    Contact(
        name="David Brown", email="david.brown@design.co",
        company="CreativeDesign", address="321 Elm St, Seattle, WA 98101",
        notes="UI/UX designer", is_favorite=0,
        phone_numbers=[PhoneNumber(phone_number="+1-206-555-0401")]
    ),
    Contact(
        name="Eva Martinez", email="eva.m@global.net",
        company="TechCorp", address="654 Maple Dr, Los Angeles, CA 90001",
        notes="Marketing director", is_favorite=0,
        phone_numbers=[PhoneNumber(phone_number="+1-213-555-0501"), PhoneNumber(phone_number="+1-213-555-0502")]
    ),
    Contact(
        name="Frank Wilson", email="frank.wilson@fintech.com",
        company="FinanceFlow", address="987 Cedar Ln, Chicago, IL 60601",
        notes="Financial advisor, quarterly meetings", is_favorite=1,
        phone_numbers=[PhoneNumber(phone_number="+1-312-555-0601")]
    ),
    Contact(
        name="Grace Lee", email="grace.lee@health.org",
        company="HealthFirst", address="147 Birch Way, Boston, MA 02101",
        notes="Healthcare consultant", is_favorite=0,
        phone_numbers=[PhoneNumber(phone_number="+1-617-555-0701")]
    ),
    Contact(
        name="Henry Davis", email="henry.d@logistics.com",
        company="DataFlow Inc", address="258 Spruce Court, Denver, CO 80201",
        notes="Logistics manager", is_favorite=0,
        phone_numbers=[PhoneNumber(phone_number="+1-303-555-0801"), PhoneNumber(phone_number="+1-303-555-0802")]
    ),
    Contact(
        name="Iris Chen", email="iris.chen@ai-labs.com",
        company="AI Labs", address="369 Walnut Pl, Portland, OR 97201",
        notes="AI researcher, PhD", is_favorite=1,
        phone_numbers=[PhoneNumber(phone_number="+1-503-555-0901")]
    ),
    Contact(
        name="Jack Thompson", email="jack.t@media.tv",
        company="MediaWorks", address="741 Ash Blvd, Miami, FL 33101",
        notes="Content producer, TV shows", is_favorite=0,
        phone_numbers=[PhoneNumber(phone_number="+1-305-555-1001")]
    ),
]
