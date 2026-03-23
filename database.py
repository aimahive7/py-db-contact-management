"""
database.py - SQLite database handler for Contact Management Application.
Manages all CRUD operations, search, filtering, and favorites.
"""

import sqlite3
import os
import shutil
from datetime import datetime
from typing import List, Optional, Tuple
from models import Contact, PhoneNumber


class DatabaseHandler:
    """Handles all SQLite database operations for contacts."""

    DB_NAME = "contacts.db"

    def __init__(self, db_path: Optional[str] = None):
        """Initialize database connection and create tables."""
        if db_path:
            self.db_path = db_path
        else:
            self.db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), self.DB_NAME)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    def _create_tables(self):
        """Create contacts and phone_numbers tables if they don't exist."""
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT DEFAULT '',
                company TEXT DEFAULT '',
                address TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                image_path TEXT DEFAULT '',
                is_favorite INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS phone_numbers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER NOT NULL,
                phone_number TEXT NOT NULL,
                FOREIGN KEY (contact_id) REFERENCES contacts(id) ON DELETE CASCADE
            )
        """)
        self.conn.commit()

    # ─── CRUD Operations ───────────────────────────────────────────

    def create_contact(self, contact: Contact) -> int:
        """Insert a new contact and its phone numbers. Returns the new contact id."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO contacts (name, email, company, address, notes, image_path, is_favorite)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            contact.name, contact.email, contact.company,
            contact.address, contact.notes, contact.image_path,
            contact.is_favorite
        ))
        contact_id = cursor.lastrowid
        # Insert phone numbers
        for phone in contact.phone_numbers:
            cursor.execute(
                "INSERT INTO phone_numbers (contact_id, phone_number) VALUES (?, ?)",
                (contact_id, phone.phone_number)
            )
        self.conn.commit()
        return contact_id

    def update_contact(self, contact: Contact):
        """Update an existing contact and replace its phone numbers."""
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE contacts
            SET name=?, email=?, company=?, address=?, notes=?, image_path=?, is_favorite=?
            WHERE id=?
        """, (
            contact.name, contact.email, contact.company,
            contact.address, contact.notes, contact.image_path,
            contact.is_favorite, contact.id
        ))
        # Delete old phone numbers and re-insert
        cursor.execute("DELETE FROM phone_numbers WHERE contact_id=?", (contact.id,))
        for phone in contact.phone_numbers:
            cursor.execute(
                "INSERT INTO phone_numbers (contact_id, phone_number) VALUES (?, ?)",
                (contact.id, phone.phone_number)
            )
        self.conn.commit()

    def delete_contact(self, contact_id: int):
        """Delete a contact by id (cascades to phone numbers)."""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM contacts WHERE id=?", (contact_id,))
        self.conn.commit()

    def get_contact_by_id(self, contact_id: int) -> Optional[Contact]:
        """Retrieve a single contact with its phone numbers."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contacts WHERE id=?", (contact_id,))
        row = cursor.fetchone()
        if not row:
            return None
        contact = self._row_to_contact(row)
        contact.phone_numbers = self._get_phones_for_contact(contact_id)
        return contact

    def get_all_contacts(self) -> List[Contact]:
        """Retrieve all contacts with their phone numbers."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contacts ORDER BY name ASC")
        contacts = []
        for row in cursor.fetchall():
            contact = self._row_to_contact(row)
            contact.phone_numbers = self._get_phones_for_contact(contact.id)
            contacts.append(contact)
        return contacts

    # ─── Search & Filter ───────────────────────────────────────────

    def search_contacts(self, query: str) -> List[Contact]:
        """Search contacts by name or phone number (real-time search)."""
        cursor = self.conn.cursor()
        like_query = f"%{query}%"
        cursor.execute("""
            SELECT DISTINCT c.* FROM contacts c
            LEFT JOIN phone_numbers p ON c.id = p.contact_id
            WHERE c.name LIKE ? OR p.phone_number LIKE ? OR c.email LIKE ?
            ORDER BY c.name ASC
        """, (like_query, like_query, like_query))
        contacts = []
        for row in cursor.fetchall():
            contact = self._row_to_contact(row)
            contact.phone_numbers = self._get_phones_for_contact(contact.id)
            contacts.append(contact)
        return contacts

    def filter_by_company(self, company: str) -> List[Contact]:
        """Filter contacts by company name."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contacts WHERE company=? ORDER BY name ASC", (company,))
        contacts = []
        for row in cursor.fetchall():
            contact = self._row_to_contact(row)
            contact.phone_numbers = self._get_phones_for_contact(contact.id)
            contacts.append(contact)
        return contacts

    def get_all_companies(self) -> List[str]:
        """Get a list of all unique company names."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT company FROM contacts WHERE company != '' ORDER BY company ASC")
        return [row[0] for row in cursor.fetchall()]

    # ─── Favorites ─────────────────────────────────────────────────

    def toggle_favorite(self, contact_id: int):
        """Toggle the is_favorite flag for a contact."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT is_favorite FROM contacts WHERE id=?", (contact_id,))
        row = cursor.fetchone()
        if row:
            new_val = 0 if row[0] else 1
            cursor.execute("UPDATE contacts SET is_favorite=? WHERE id=?", (new_val, contact_id))
            self.conn.commit()

    def get_favorites(self) -> List[Contact]:
        """Get all favorite contacts."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contacts WHERE is_favorite=1 ORDER BY name ASC")
        contacts = []
        for row in cursor.fetchall():
            contact = self._row_to_contact(row)
            contact.phone_numbers = self._get_phones_for_contact(contact.id)
            contacts.append(contact)
        return contacts

    # ─── Sorting ───────────────────────────────────────────────────

    def get_contacts_sorted(self, sort_by: str = "name_asc") -> List[Contact]:
        """Get contacts sorted by given criteria."""
        cursor = self.conn.cursor()
        if sort_by == "name_desc":
            cursor.execute("SELECT * FROM contacts ORDER BY name DESC")
        elif sort_by == "recent":
            cursor.execute("SELECT * FROM contacts ORDER BY created_at DESC")
        else:  # name_asc (default)
            cursor.execute("SELECT * FROM contacts ORDER BY name ASC")
        contacts = []
        for row in cursor.fetchall():
            contact = self._row_to_contact(row)
            contact.phone_numbers = self._get_phones_for_contact(contact.id)
            contacts.append(contact)
        return contacts

    # ─── Backup & Restore ──────────────────────────────────────────

    def backup(self, backup_path: str):
        """Create a backup copy of the database file."""
        self.conn.commit()
        shutil.copy2(self.db_path, backup_path)

    def restore(self, backup_path: str):
        """Restore database from a backup file."""
        self.conn.close()
        shutil.copy2(backup_path, self.db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")

    # ─── Helpers ───────────────────────────────────────────────────

    def _row_to_contact(self, row: tuple) -> Contact:
        """Convert a database row to a Contact object."""
        return Contact(
            id=row[0],
            name=row[1],
            email=row[2],
            company=row[3],
            address=row[4],
            notes=row[5],
            image_path=row[6],
            is_favorite=row[7],
            created_at=row[8],
        )

    def _get_phones_for_contact(self, contact_id: int) -> List[PhoneNumber]:
        """Get all phone numbers for a given contact."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM phone_numbers WHERE contact_id=?", (contact_id,))
        return [
            PhoneNumber(id=row[0], contact_id=row[1], phone_number=row[2])
            for row in cursor.fetchall()
        ]

    def get_contact_count(self) -> int:
        """Get total number of contacts."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM contacts")
        return cursor.fetchone()[0]

    def close(self):
        """Close the database connection."""
        self.conn.close()
