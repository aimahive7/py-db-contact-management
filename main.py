"""
main.py - Entry point for the Contact Management Application.
Initializes the database, loads sample data on first run, and launches the GUI.
"""

import os
import sys
from database import DatabaseHandler
from utils import SAMPLE_CONTACTS
from ui import App


def main():
    """Initialize and launch the Contact Management Application."""
    # Initialize the database
    db = DatabaseHandler()

    # Insert sample data on first run (if database is empty)
    if db.get_contact_count() == 0:
        print("First run detected — inserting sample contacts...")
        for contact in SAMPLE_CONTACTS:
            db.create_contact(contact)
        print(f"Inserted {len(SAMPLE_CONTACTS)} sample contacts.")

    # Launch the GUI
    app = App(db)

    # Handle clean shutdown
    def on_closing():
        db.close()
        app.destroy()

    app.protocol("WM_DELETE_WINDOW", on_closing)
    app.mainloop()


if __name__ == "__main__":
    main()
