# 📇 Contact Manager Pro

A full-featured desktop Contact Management Application built with Python, Tkinter, and SQLite.

## Features

- **CRUD Operations** — Add, edit, delete, and view contacts
- **Rich Contact Fields** — Name, multiple phones, email, company, address, notes, profile image
- **Real-time Search** — Instant search by name, phone, or email
- **Company Filter** — Filter contacts by company name
- **Sorting** — Sort by Name (A→Z / Z→A) or Recently Added
- **Favorites** — Mark/unmark contacts as favorites, view favorites list
- **Dark/Light Theme** — Toggle between dark and light modes
- **CSV Import/Export** — Export all contacts to CSV or import from CSV
- **Backup & Restore** — Save and restore the SQLite database
- **Profile Image** — Upload and preview contact profile images
- **Keyboard Shortcuts** — Ctrl+N, Ctrl+F, Ctrl+E, Del, Ctrl+S, Esc

## Tech Stack

- **Language:** Python 3
- **GUI:** Tkinter (with ttk widgets)
- **Database:** SQLite3 (local file)
- **Image:** Pillow (PIL) for profile image handling
- **Architecture:** MVC pattern with OOP

## Setup

### Prerequisites
- Python 3.8+
- `pip install Pillow`

### Run
```bash
python main.py
```

On first run, 10 sample contacts are automatically inserted.

## File Structure

```
main.py       — Application entry point
models.py     — Data model classes (Contact, PhoneNumber)
database.py   — SQLite database handler (CRUD, search, filter, sort)
ui.py         — Tkinter GUI (sidebar, table, forms, themes)
utils.py      — Validation, CSV import/export, sample data
README.md     — This file
```

## Keyboard Shortcuts

| Shortcut | Action             |
|----------|--------------------|
| Ctrl+N   | New Contact        |
| Ctrl+F   | Focus Search Bar   |
| Ctrl+S   | Save (in form)     |
| Ctrl+E   | Export to CSV      |
| Delete   | Delete Selected    |
| Escape   | Close Form         |

## CSV Format

For importing contacts, use this CSV header:

```
Name,Email,Company,Address,Notes,Phone Numbers,Favorite
```

Multiple phone numbers should be separated by semicolons (`;`).
