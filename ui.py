"""
ui.py - Tkinter GUI for Contact Management Application.
Implements the View and Controller layers of MVC architecture.
Features: sidebar navigation, contact table, search, forms, dark/light theme.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk, ImageDraw
import os
from typing import Optional, Callable
from models import Contact, PhoneNumber
from database import DatabaseHandler
from utils import (
    validate_email, validate_phone, validate_name,
    export_to_csv, import_from_csv, create_backup_filename
)

# ─── Theme Definitions ────────────────────────────────────────────

DARK_THEME = {
    "bg": "#1a1b2e",
    "sidebar_bg": "#12132a",
    "card_bg": "#232540",
    "fg": "#e8e8f0",
    "fg_dim": "#8888aa",
    "accent": "#6c63ff",
    "accent_hover": "#5a52e0",
    "accent_light": "#8b83ff",
    "entry_bg": "#2a2c4e",
    "entry_fg": "#e8e8f0",
    "entry_border": "#3a3c5e",
    "table_bg": "#1e2040",
    "table_alt": "#262848",
    "table_select": "#6c63ff",
    "table_header_bg": "#2a2c50",
    "danger": "#ff4757",
    "danger_hover": "#ff6b7a",
    "success": "#2ed573",
    "warning": "#ffa502",
    "star": "#ffd700",
    "star_empty": "#4a4c6e",
    "search_bg": "#2a2c4e",
    "scrollbar": "#3a3c5e",
    "btn_secondary_bg": "#2a2c4e",
    "btn_secondary_hover": "#3a3c5e",
}

LIGHT_THEME = {
    "bg": "#f0f2f5",
    "sidebar_bg": "#ffffff",
    "card_bg": "#ffffff",
    "fg": "#1a1a2e",
    "fg_dim": "#666688",
    "accent": "#6c63ff",
    "accent_hover": "#5a52e0",
    "accent_light": "#8b83ff",
    "entry_bg": "#f5f5fa",
    "entry_fg": "#1a1a2e",
    "entry_border": "#d0d0e0",
    "table_bg": "#ffffff",
    "table_alt": "#f8f8fc",
    "table_select": "#6c63ff",
    "table_header_bg": "#eeeef5",
    "danger": "#ff4757",
    "danger_hover": "#ff6b7a",
    "success": "#2ed573",
    "warning": "#ffa502",
    "star": "#ffd700",
    "star_empty": "#ccccdd",
    "search_bg": "#f5f5fa",
    "scrollbar": "#d0d0e0",
    "btn_secondary_bg": "#eeeef5",
    "btn_secondary_hover": "#d8d8e5",
}


class App(tk.Tk):
    """Main application window — acts as the Controller."""

    def __init__(self, db: DatabaseHandler):
        super().__init__()
        self.db = db
        self.theme = DARK_THEME
        self.is_dark = True
        self.current_view = "all"  # "all", "favorites"
        self.current_sort = "name_asc"

        # Window configuration
        self.title("📇 Contact Manager Pro")
        self.geometry("1200x750")
        self.minsize(1000, 600)
        self.configure(bg=self.theme["bg"])

        # Try to set icon
        try:
            self.iconbitmap(default="")  # Prevent tkinter from using default icon
        except Exception:
            pass

        self._build_ui()
        self._bind_shortcuts()
        self.refresh_contacts()

    # ─── Build UI ──────────────────────────────────────────────────

    def _build_ui(self):
        """Build the complete user interface."""
        # Main container
        self.main_frame = tk.Frame(self, bg=self.theme["bg"])
        self.main_frame.pack(fill="both", expand=True)

        # Sidebar
        self._build_sidebar()

        # Content area
        self.content_frame = tk.Frame(self.main_frame, bg=self.theme["bg"])
        self.content_frame.pack(side="left", fill="both", expand=True, padx=0, pady=0)

        self._build_header()
        self._build_filter_bar()
        self._build_table()
        self._build_status_bar()

    def _build_sidebar(self):
        """Build the sidebar navigation panel."""
        self.sidebar = tk.Frame(self.main_frame, bg=self.theme["sidebar_bg"], width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # App title
        title_frame = tk.Frame(self.sidebar, bg=self.theme["sidebar_bg"])
        title_frame.pack(fill="x", padx=15, pady=(20, 5))

        tk.Label(
            title_frame, text="📇", font=("Segoe UI Emoji", 24),
            bg=self.theme["sidebar_bg"], fg=self.theme["fg"]
        ).pack(anchor="w")

        tk.Label(
            title_frame, text="Contact Manager", font=("Segoe UI", 14, "bold"),
            bg=self.theme["sidebar_bg"], fg=self.theme["fg"]
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            title_frame, text="Pro Edition", font=("Segoe UI", 9),
            bg=self.theme["sidebar_bg"], fg=self.theme["accent"]
        ).pack(anchor="w")

        # Separator
        sep = tk.Frame(self.sidebar, bg=self.theme["entry_border"], height=1)
        sep.pack(fill="x", padx=15, pady=15)

        # Navigation buttons
        nav_frame = tk.Frame(self.sidebar, bg=self.theme["sidebar_bg"])
        nav_frame.pack(fill="x", padx=10)

        self.nav_buttons = {}
        nav_items = [
            ("all", "👥  All Contacts", self._show_all_contacts),
            ("favorites", "⭐  Favorites", self._show_favorites),
        ]
        for key, text, cmd in nav_items:
            btn = tk.Button(
                nav_frame, text=text, font=("Segoe UI", 11),
                bg=self.theme["sidebar_bg"], fg=self.theme["fg"],
                activebackground=self.theme["accent"], activeforeground="#fff",
                bd=0, cursor="hand2", anchor="w", padx=12, pady=8,
                command=cmd, relief="flat"
            )
            btn.pack(fill="x", pady=2)
            btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=self.theme["card_bg"]))
            btn.bind("<Leave>", lambda e, b=btn, k=key: b.configure(
                bg=self.theme["accent"] if k == self.current_view else self.theme["sidebar_bg"]
            ))
            self.nav_buttons[key] = btn

        self._highlight_nav("all")

        # Separator
        sep2 = tk.Frame(self.sidebar, bg=self.theme["entry_border"], height=1)
        sep2.pack(fill="x", padx=15, pady=15)

        # Action buttons
        actions_frame = tk.Frame(self.sidebar, bg=self.theme["sidebar_bg"])
        actions_frame.pack(fill="x", padx=10)

        action_items = [
            ("📥  Import CSV", self._import_csv),
            ("📤  Export CSV", self._export_csv),
            ("💾  Backup DB", self._backup_db),
            ("🔄  Restore DB", self._restore_db),
        ]
        for text, cmd in action_items:
            btn = tk.Button(
                actions_frame, text=text, font=("Segoe UI", 10),
                bg=self.theme["sidebar_bg"], fg=self.theme["fg_dim"],
                activebackground=self.theme["card_bg"], activeforeground=self.theme["fg"],
                bd=0, cursor="hand2", anchor="w", padx=12, pady=6,
                command=cmd, relief="flat"
            )
            btn.pack(fill="x", pady=1)
            btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=self.theme["card_bg"], fg=self.theme["fg"]))
            btn.bind("<Leave>", lambda e, b=btn: b.configure(bg=self.theme["sidebar_bg"], fg=self.theme["fg_dim"]))

        # Theme toggle at bottom
        toggle_frame = tk.Frame(self.sidebar, bg=self.theme["sidebar_bg"])
        toggle_frame.pack(side="bottom", fill="x", padx=15, pady=15)

        self.theme_btn = tk.Button(
            toggle_frame, text="☀️  Light Mode", font=("Segoe UI", 10),
            bg=self.theme["btn_secondary_bg"], fg=self.theme["fg"],
            activebackground=self.theme["btn_secondary_hover"],
            bd=0, cursor="hand2", padx=12, pady=8,
            command=self._toggle_theme, relief="flat"
        )
        self.theme_btn.pack(fill="x")

    def _build_header(self):
        """Build the header with search bar and action buttons."""
        header = tk.Frame(self.content_frame, bg=self.theme["bg"])
        header.pack(fill="x", padx=25, pady=(20, 10))

        # Left side — title
        left = tk.Frame(header, bg=self.theme["bg"])
        left.pack(side="left", fill="y")

        self.view_title = tk.Label(
            left, text="All Contacts", font=("Segoe UI", 20, "bold"),
            bg=self.theme["bg"], fg=self.theme["fg"]
        )
        self.view_title.pack(anchor="w")

        self.contact_count_label = tk.Label(
            left, text="0 contacts", font=("Segoe UI", 10),
            bg=self.theme["bg"], fg=self.theme["fg_dim"]
        )
        self.contact_count_label.pack(anchor="w")

        # Right side — search + add button
        right = tk.Frame(header, bg=self.theme["bg"])
        right.pack(side="right", fill="y")

        # Search
        search_frame = tk.Frame(right, bg=self.theme["search_bg"], bd=0, highlightthickness=1,
                                highlightbackground=self.theme["entry_border"],
                                highlightcolor=self.theme["accent"])
        search_frame.pack(side="left", padx=(0, 10))

        tk.Label(
            search_frame, text="🔍", font=("Segoe UI Emoji", 11),
            bg=self.theme["search_bg"], fg=self.theme["fg_dim"]
        ).pack(side="left", padx=(10, 5))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self._on_search())
        self.search_entry = tk.Entry(
            search_frame, textvariable=self.search_var,
            font=("Segoe UI", 11), bg=self.theme["search_bg"],
            fg=self.theme["entry_fg"], insertbackground=self.theme["fg"],
            bd=0, width=25, highlightthickness=0
        )
        self.search_entry.pack(side="left", padx=5, pady=8, ipady=2)

        # New Contact button
        self.add_btn = tk.Button(
            right, text="＋  New Contact", font=("Segoe UI", 11, "bold"),
            bg=self.theme["accent"], fg="#ffffff",
            activebackground=self.theme["accent_hover"], activeforeground="#ffffff",
            bd=0, cursor="hand2", padx=18, pady=8,
            command=self._open_add_form, relief="flat"
        )
        self.add_btn.pack(side="left")
        self.add_btn.bind("<Enter>", lambda e: self.add_btn.configure(bg=self.theme["accent_hover"]))
        self.add_btn.bind("<Leave>", lambda e: self.add_btn.configure(bg=self.theme["accent"]))

    def _build_filter_bar(self):
        """Build the filter and sort bar."""
        bar = tk.Frame(self.content_frame, bg=self.theme["bg"])
        bar.pack(fill="x", padx=25, pady=(0, 10))

        # Company filter
        tk.Label(
            bar, text="Company:", font=("Segoe UI", 10),
            bg=self.theme["bg"], fg=self.theme["fg_dim"]
        ).pack(side="left")

        self.company_var = tk.StringVar(value="All")
        self.company_combo = ttk.Combobox(
            bar, textvariable=self.company_var, state="readonly",
            width=20, font=("Segoe UI", 10)
        )
        self.company_combo.pack(side="left", padx=(5, 15))
        self.company_combo.bind("<<ComboboxSelected>>", self._on_company_filter)

        # Sort
        tk.Label(
            bar, text="Sort:", font=("Segoe UI", 10),
            bg=self.theme["bg"], fg=self.theme["fg_dim"]
        ).pack(side="left")

        self.sort_var = tk.StringVar(value="Name (A→Z)")
        self.sort_combo = ttk.Combobox(
            bar, textvariable=self.sort_var, state="readonly",
            values=["Name (A→Z)", "Name (Z→A)", "Recently Added"],
            width=16, font=("Segoe UI", 10)
        )
        self.sort_combo.pack(side="left", padx=5)
        self.sort_combo.bind("<<ComboboxSelected>>", self._on_sort_change)

    def _build_table(self):
        """Build the contacts table using Treeview."""
        table_frame = tk.Frame(self.content_frame, bg=self.theme["card_bg"])
        table_frame.pack(fill="both", expand=True, padx=25, pady=(0, 10))

        # Configure style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Contacts.Treeview",
                        background=self.theme["table_bg"],
                        foreground=self.theme["fg"],
                        fieldbackground=self.theme["table_bg"],
                        font=("Segoe UI", 11),
                        rowheight=38,
                        borderwidth=0)
        style.configure("Contacts.Treeview.Heading",
                        background=self.theme["table_header_bg"],
                        foreground=self.theme["fg"],
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0,
                        relief="flat")
        style.map("Contacts.Treeview",
                  background=[("selected", self.theme["table_select"])],
                  foreground=[("selected", "#ffffff")])
        style.map("Contacts.Treeview.Heading",
                  background=[("active", self.theme["accent"])])

        # Columns
        columns = ("fav", "name", "phone", "email", "company")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings",
            style="Contacts.Treeview", selectmode="browse"
        )

        self.tree.heading("fav", text="★")
        self.tree.heading("name", text="Name")
        self.tree.heading("phone", text="Phone")
        self.tree.heading("email", text="Email")
        self.tree.heading("company", text="Company")

        self.tree.column("fav", width=40, minwidth=40, stretch=False, anchor="center")
        self.tree.column("name", width=200, minwidth=150)
        self.tree.column("phone", width=180, minwidth=130)
        self.tree.column("email", width=220, minwidth=150)
        self.tree.column("company", width=160, minwidth=120)

        # Alternating row colors
        self.tree.tag_configure("odd", background=self.theme["table_bg"])
        self.tree.tag_configure("even", background=self.theme["table_alt"])

        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        # Bind events
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)

    def _build_status_bar(self):
        """Build the bottom status bar."""
        self.status_bar = tk.Frame(self.content_frame, bg=self.theme["card_bg"], height=32)
        self.status_bar.pack(fill="x", padx=25, pady=(0, 15))

        self.status_label = tk.Label(
            self.status_bar, text="Ready", font=("Segoe UI", 9),
            bg=self.theme["card_bg"], fg=self.theme["fg_dim"],
            padx=10, pady=5
        )
        self.status_label.pack(side="left")

        # Keyboard shortcut hints
        shortcuts = tk.Label(
            self.status_bar, text="Ctrl+N: New  |  Ctrl+F: Search  |  Del: Delete  |  Ctrl+E: Export",
            font=("Segoe UI", 9), bg=self.theme["card_bg"], fg=self.theme["fg_dim"],
            padx=10, pady=5
        )
        shortcuts.pack(side="right")

    # ─── Keyboard Shortcuts ────────────────────────────────────────

    def _bind_shortcuts(self):
        """Bind keyboard shortcuts."""
        self.bind("<Control-n>", lambda e: self._open_add_form())
        self.bind("<Control-N>", lambda e: self._open_add_form())
        self.bind("<Control-f>", lambda e: self.search_entry.focus_set())
        self.bind("<Control-F>", lambda e: self.search_entry.focus_set())
        self.bind("<Control-e>", lambda e: self._export_csv())
        self.bind("<Control-E>", lambda e: self._export_csv())
        self.bind("<Delete>", self._on_delete_key)

    # ─── Data Operations (Controller) ──────────────────────────────

    def refresh_contacts(self, contacts=None):
        """Refresh the contacts table."""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        if contacts is None:
            if self.current_view == "favorites":
                contacts = self.db.get_favorites()
            else:
                sort_map = {
                    "Name (A→Z)": "name_asc",
                    "Name (Z→A)": "name_desc",
                    "Recently Added": "recent"
                }
                sort_key = sort_map.get(self.sort_var.get(), "name_asc")
                contacts = self.db.get_contacts_sorted(sort_key)

        # Update company filter options
        companies = self.db.get_all_companies()
        self.company_combo['values'] = ["All"] + companies

        for i, contact in enumerate(contacts):
            fav_icon = "★" if contact.is_favorite else "☆"
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert("", "end", iid=str(contact.id), values=(
                fav_icon,
                contact.name,
                contact.get_primary_phone(),
                contact.email,
                contact.company
            ), tags=(tag,))

        # Update count
        total = self.db.get_contact_count()
        shown = len(contacts)
        if self.current_view == "favorites":
            self.contact_count_label.config(text=f"{shown} favorite(s) of {total} total")
        else:
            self.contact_count_label.config(text=f"{shown} contacts")

        self._set_status(f"Showing {shown} contacts")

    def _on_search(self):
        """Handle real-time search."""
        query = self.search_var.get().strip()
        if query:
            results = self.db.search_contacts(query)
            self.refresh_contacts(results)
        else:
            self.refresh_contacts()

    def _on_company_filter(self, event=None):
        """Filter contacts by company."""
        company = self.company_var.get()
        if company == "All":
            self.refresh_contacts()
        else:
            contacts = self.db.filter_by_company(company)
            self.refresh_contacts(contacts)

    def _on_sort_change(self, event=None):
        """Handle sort change."""
        self.refresh_contacts()

    def _on_double_click(self, event):
        """Open edit form on double-click."""
        item = self.tree.selection()
        if item:
            contact_id = int(item[0])
            contact = self.db.get_contact_by_id(contact_id)
            if contact:
                # Check if clicked on favorite column
                col = self.tree.identify_column(event.x)
                if col == "#1":  # Favorite column
                    self.db.toggle_favorite(contact_id)
                    self.refresh_contacts()
                else:
                    self._open_edit_form(contact)

    def _on_right_click(self, event):
        """Show context menu on right-click."""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            menu = tk.Menu(self, tearoff=0, bg=self.theme["card_bg"],
                          fg=self.theme["fg"], font=("Segoe UI", 10),
                          activebackground=self.theme["accent"],
                          activeforeground="#fff")
            menu.add_command(label="✏️  Edit", command=lambda: self._edit_selected())
            menu.add_command(label="⭐ Toggle Favorite", command=lambda: self._toggle_fav_selected())
            menu.add_separator()
            menu.add_command(label="🗑️  Delete", command=lambda: self._delete_selected())
            menu.post(event.x_root, event.y_root)

    def _on_delete_key(self, event):
        """Delete selected contact on Delete key."""
        self._delete_selected()

    def _edit_selected(self):
        """Edit the currently selected contact."""
        item = self.tree.selection()
        if item:
            contact_id = int(item[0])
            contact = self.db.get_contact_by_id(contact_id)
            if contact:
                self._open_edit_form(contact)

    def _toggle_fav_selected(self):
        """Toggle favorite on selected contact."""
        item = self.tree.selection()
        if item:
            contact_id = int(item[0])
            self.db.toggle_favorite(contact_id)
            self.refresh_contacts()

    def _delete_selected(self):
        """Delete the currently selected contact."""
        item = self.tree.selection()
        if not item:
            messagebox.showinfo("Delete", "Please select a contact to delete.", parent=self)
            return
        contact_id = int(item[0])
        contact = self.db.get_contact_by_id(contact_id)
        if contact:
            result = messagebox.askyesno(
                "Delete Contact",
                f"Are you sure you want to delete '{contact.name}'?",
                parent=self
            )
            if result:
                self.db.delete_contact(contact_id)
                self.refresh_contacts()
                self._set_status(f"Deleted: {contact.name}")

    # ─── Navigation ────────────────────────────────────────────────

    def _show_all_contacts(self):
        self.current_view = "all"
        self.view_title.config(text="All Contacts")
        self._highlight_nav("all")
        self.refresh_contacts()

    def _show_favorites(self):
        self.current_view = "favorites"
        self.view_title.config(text="⭐ Favorite Contacts")
        self._highlight_nav("favorites")
        self.refresh_contacts()

    def _highlight_nav(self, active_key):
        """Highlight the active navigation button."""
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(bg=self.theme["accent"], fg="#ffffff")
            else:
                btn.configure(bg=self.theme["sidebar_bg"], fg=self.theme["fg"])

    # ─── Form Dialogs ─────────────────────────────────────────────

    def _open_add_form(self):
        """Open the Add Contact form."""
        ContactFormDialog(self, self.db, self.theme, on_save=self.refresh_contacts)

    def _open_edit_form(self, contact: Contact):
        """Open the Edit Contact form."""
        ContactFormDialog(self, self.db, self.theme, contact=contact, on_save=self.refresh_contacts)

    # ─── Import / Export ───────────────────────────────────────────

    def _export_csv(self):
        """Export contacts to CSV file."""
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Export Contacts to CSV",
            parent=self
        )
        if filepath:
            contacts = self.db.get_all_contacts()
            success, msg = export_to_csv(contacts, filepath)
            if success:
                messagebox.showinfo("Export", msg, parent=self)
                self._set_status(f"Exported to {os.path.basename(filepath)}")
            else:
                messagebox.showerror("Export Error", msg, parent=self)

    def _import_csv(self):
        """Import contacts from CSV file."""
        filepath = filedialog.askopenfilename(
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Import Contacts from CSV",
            parent=self
        )
        if filepath:
            contacts, errors = import_from_csv(filepath)
            imported = 0
            for contact in contacts:
                self.db.create_contact(contact)
                imported += 1
            self.refresh_contacts()
            msg = f"Successfully imported {imported} contacts."
            if errors:
                msg += f"\n\nWarnings:\n" + "\n".join(errors[:10])
            messagebox.showinfo("Import", msg, parent=self)
            self._set_status(f"Imported {imported} contacts")

    # ─── Backup / Restore ─────────────────────────────────────────

    def _backup_db(self):
        """Create a backup of the database."""
        backup_name = create_backup_filename()
        filepath = filedialog.asksaveasfilename(
            initialfile=backup_name,
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db"), ("All files", "*.*")],
            title="Backup Database",
            parent=self
        )
        if filepath:
            try:
                self.db.backup(filepath)
                messagebox.showinfo("Backup", f"Database backed up to:\n{filepath}", parent=self)
                self._set_status(f"Backup saved: {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Backup Error", str(e), parent=self)

    def _restore_db(self):
        """Restore the database from a backup file."""
        filepath = filedialog.askopenfilename(
            filetypes=[("SQLite Database", "*.db"), ("All files", "*.*")],
            title="Restore Database from Backup",
            parent=self
        )
        if filepath:
            result = messagebox.askyesno(
                "Restore",
                "This will replace ALL current data with the backup. Continue?",
                parent=self
            )
            if result:
                try:
                    self.db.restore(filepath)
                    self.refresh_contacts()
                    messagebox.showinfo("Restore", "Database restored successfully!", parent=self)
                    self._set_status("Database restored from backup")
                except Exception as e:
                    messagebox.showerror("Restore Error", str(e), parent=self)

    # ─── Theme Toggle ─────────────────────────────────────────────

    def _toggle_theme(self):
        """Toggle between dark and light themes."""
        self.is_dark = not self.is_dark
        self.theme = DARK_THEME if self.is_dark else LIGHT_THEME
        self.theme_btn.config(text="☀️  Light Mode" if self.is_dark else "🌙  Dark Mode")
        self._apply_theme()

    def _apply_theme(self):
        """Re-apply theme colors to all widgets."""
        t = self.theme
        self.configure(bg=t["bg"])
        self.main_frame.configure(bg=t["bg"])
        self.content_frame.configure(bg=t["bg"])

        # Recursively update all widgets
        self._apply_theme_recursive(self.main_frame, t)

        # Re-apply treeview style
        style = ttk.Style()
        style.configure("Contacts.Treeview",
                        background=t["table_bg"],
                        foreground=t["fg"],
                        fieldbackground=t["table_bg"])
        style.configure("Contacts.Treeview.Heading",
                        background=t["table_header_bg"],
                        foreground=t["fg"])
        style.map("Contacts.Treeview",
                  background=[("selected", t["table_select"])],
                  foreground=[("selected", "#ffffff")])

        self.tree.tag_configure("odd", background=t["table_bg"])
        self.tree.tag_configure("even", background=t["table_alt"])

        # Sidebar specifics
        self.sidebar.configure(bg=t["sidebar_bg"])
        self._highlight_nav(self.current_view)

        # Theme button
        self.theme_btn.config(bg=t["btn_secondary_bg"], fg=t["fg"])

        # Add button
        self.add_btn.config(bg=t["accent"], fg="#ffffff")

        self.refresh_contacts()

    def _apply_theme_recursive(self, widget, t):
        """Recursively apply theme to all child widgets."""
        for child in widget.winfo_children():
            widget_type = child.winfo_class()
            try:
                if widget_type == "Frame":
                    # Determine if sidebar or content
                    if child == self.sidebar or child.master == self.sidebar or self._is_descendant(child, self.sidebar):
                        child.configure(bg=t["sidebar_bg"])
                    else:
                        bg = t["card_bg"] if child in (self.status_bar,) else t["bg"]
                        child.configure(bg=bg)
                elif widget_type == "Label":
                    parent_is_sidebar = self._is_descendant(child, self.sidebar)
                    bg = t["sidebar_bg"] if parent_is_sidebar else t["bg"]
                    if child.master == self.status_bar:
                        bg = t["card_bg"]
                    child.configure(bg=bg, fg=t["fg"])
                elif widget_type == "Button":
                    pass  # Buttons handled individually
                elif widget_type == "Entry":
                    child.configure(bg=t["search_bg"], fg=t["entry_fg"], insertbackground=t["fg"])
            except tk.TclError:
                pass
            self._apply_theme_recursive(child, t)

    def _is_descendant(self, widget, ancestor):
        """Check if widget is a descendant of ancestor."""
        parent = widget.master
        while parent:
            if parent == ancestor:
                return True
            parent = parent.master
        return False

    # ─── Status ────────────────────────────────────────────────────

    def _set_status(self, text: str):
        """Update the status bar text."""
        self.status_label.config(text=text)


# ═══════════════════════════════════════════════════════════════════
# Contact Form Dialog
# ═══════════════════════════════════════════════════════════════════

class ContactFormDialog(tk.Toplevel):
    """Modal dialog for adding or editing a contact."""

    def __init__(self, parent, db: DatabaseHandler, theme: dict,
                 contact: Optional[Contact] = None, on_save: Callable = None):
        super().__init__(parent)
        self.db = db
        self.theme = theme
        self.contact = contact
        self.on_save = on_save
        self.phone_entries = []
        self.image_path = contact.image_path if contact else ""

        self.title("Edit Contact" if contact else "New Contact")
        self.geometry("520x720")
        self.resizable(False, True)
        self.configure(bg=theme["bg"])
        self.transient(parent)
        self.grab_set()

        self._build_form()

        # Bind Ctrl+S to save
        self.bind("<Control-s>", lambda e: self._save())
        self.bind("<Control-S>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - (self.winfo_width() // 2)
        y = parent.winfo_y() + (parent.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def _build_form(self):
        """Build the contact form UI."""
        t = self.theme

        # Scrollable frame
        canvas = tk.Canvas(self, bg=t["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.form_frame = tk.Frame(canvas, bg=t["bg"])

        self.form_frame.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.form_frame, anchor="nw", width=500)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=10)
        scrollbar.pack(side="right", fill="y")

        # Enable mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        form = self.form_frame
        pad = {"padx": 15, "pady": (10, 2)}

        # ─── Profile Image ────────────────────────────────────────
        img_frame = tk.Frame(form, bg=t["bg"])
        img_frame.pack(fill="x", **pad)

        self.img_label = tk.Label(img_frame, bg=t["card_bg"], width=10, height=5,
                                  relief="flat", cursor="hand2")
        self.img_label.pack(pady=10)
        self.img_label.bind("<Button-1>", lambda e: self._choose_image())

        self._update_image_preview()

        tk.Button(
            img_frame, text="📷 Choose Image", font=("Segoe UI", 9),
            bg=t["btn_secondary_bg"], fg=t["fg"], bd=0, cursor="hand2",
            command=self._choose_image, relief="flat", padx=10, pady=4
        ).pack()

        # ─── Name ─────────────────────────────────────────────────
        tk.Label(form, text="Full Name *", font=("Segoe UI", 10, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(anchor="w", **pad)
        self.name_entry = self._create_entry(form)
        if self.contact:
            self.name_entry.insert(0, self.contact.name)

        # ─── Email ─────────────────────────────────────────────────
        tk.Label(form, text="Email Address", font=("Segoe UI", 10, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(anchor="w", **pad)
        self.email_entry = self._create_entry(form)
        if self.contact:
            self.email_entry.insert(0, self.contact.email)

        # ─── Phone Numbers ─────────────────────────────────────────
        tk.Label(form, text="Phone Numbers", font=("Segoe UI", 10, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(anchor="w", **pad)

        self.phones_frame = tk.Frame(form, bg=t["bg"])
        self.phones_frame.pack(fill="x", padx=15)

        if self.contact and self.contact.phone_numbers:
            for phone in self.contact.phone_numbers:
                self._add_phone_row(phone.phone_number)
        else:
            self._add_phone_row()

        tk.Button(
            form, text="＋ Add Phone", font=("Segoe UI", 9),
            bg=t["btn_secondary_bg"], fg=t["accent"], bd=0, cursor="hand2",
            command=lambda: self._add_phone_row(), relief="flat", padx=10, pady=4
        ).pack(anchor="w", padx=15, pady=(5, 0))

        # ─── Company ──────────────────────────────────────────────
        tk.Label(form, text="Company", font=("Segoe UI", 10, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(anchor="w", **pad)
        self.company_entry = self._create_entry(form)
        if self.contact:
            self.company_entry.insert(0, self.contact.company)

        # ─── Address ──────────────────────────────────────────────
        tk.Label(form, text="Address", font=("Segoe UI", 10, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(anchor="w", **pad)
        self.address_entry = self._create_entry(form)
        if self.contact:
            self.address_entry.insert(0, self.contact.address)

        # ─── Notes ─────────────────────────────────────────────────
        tk.Label(form, text="Notes", font=("Segoe UI", 10, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(anchor="w", **pad)
        self.notes_text = tk.Text(
            form, font=("Segoe UI", 11), bg=t["entry_bg"],
            fg=t["entry_fg"], insertbackground=t["fg"],
            bd=0, height=4, wrap="word",
            highlightthickness=1, highlightbackground=t["entry_border"],
            highlightcolor=t["accent"]
        )
        self.notes_text.pack(fill="x", padx=15, pady=(2, 10))
        if self.contact:
            self.notes_text.insert("1.0", self.contact.notes)

        # ─── Favorite Toggle ──────────────────────────────────────
        self.fav_var = tk.IntVar(value=self.contact.is_favorite if self.contact else 0)
        fav_check = tk.Checkbutton(
            form, text="⭐ Mark as Favorite", font=("Segoe UI", 10),
            variable=self.fav_var, bg=t["bg"], fg=t["fg"],
            selectcolor=t["entry_bg"], activebackground=t["bg"],
            activeforeground=t["fg"], cursor="hand2"
        )
        fav_check.pack(anchor="w", padx=15, pady=5)

        # ─── Buttons ──────────────────────────────────────────────
        btn_frame = tk.Frame(form, bg=t["bg"])
        btn_frame.pack(fill="x", padx=15, pady=(15, 20))

        save_btn = tk.Button(
            btn_frame, text="💾 Save Contact", font=("Segoe UI", 11, "bold"),
            bg=t["accent"], fg="#ffffff",
            activebackground=t["accent_hover"], activeforeground="#ffffff",
            bd=0, cursor="hand2", padx=25, pady=10,
            command=self._save, relief="flat"
        )
        save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))

        cancel_btn = tk.Button(
            btn_frame, text="Cancel", font=("Segoe UI", 11),
            bg=t["btn_secondary_bg"], fg=t["fg"],
            activebackground=t["btn_secondary_hover"],
            bd=0, cursor="hand2", padx=25, pady=10,
            command=self.destroy, relief="flat"
        )
        cancel_btn.pack(side="left", expand=True, fill="x", padx=(5, 0))

    def _create_entry(self, parent) -> tk.Entry:
        """Create a styled entry widget."""
        t = self.theme
        entry = tk.Entry(
            parent, font=("Segoe UI", 11), bg=t["entry_bg"],
            fg=t["entry_fg"], insertbackground=t["fg"], bd=0,
            highlightthickness=1, highlightbackground=t["entry_border"],
            highlightcolor=t["accent"]
        )
        entry.pack(fill="x", padx=15, pady=(2, 0), ipady=6)
        return entry

    def _add_phone_row(self, value: str = ""):
        """Add a phone number entry row."""
        t = self.theme
        row = tk.Frame(self.phones_frame, bg=t["bg"])
        row.pack(fill="x", pady=2)

        entry = tk.Entry(
            row, font=("Segoe UI", 11), bg=t["entry_bg"],
            fg=t["entry_fg"], insertbackground=t["fg"], bd=0,
            highlightthickness=1, highlightbackground=t["entry_border"],
            highlightcolor=t["accent"]
        )
        entry.pack(side="left", fill="x", expand=True, ipady=6)
        if value:
            entry.insert(0, value)

        remove_btn = tk.Button(
            row, text="✕", font=("Segoe UI", 10),
            bg=t["danger"], fg="#ffffff", bd=0, cursor="hand2",
            width=3, relief="flat",
            command=lambda: self._remove_phone_row(row, entry)
        )
        remove_btn.pack(side="left", padx=(5, 0), ipady=4)

        self.phone_entries.append((row, entry))

    def _remove_phone_row(self, row, entry):
        """Remove a phone number entry row."""
        if len(self.phone_entries) <= 1:
            entry.delete(0, "end")
            return
        self.phone_entries = [(r, e) for r, e in self.phone_entries if r != row]
        row.destroy()

    def _choose_image(self):
        """Open file dialog to choose a profile image."""
        filepath = filedialog.askopenfilename(
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                ("All files", "*.*")
            ],
            title="Choose Profile Image",
            parent=self
        )
        if filepath:
            self.image_path = filepath
            self._update_image_preview()

    def _update_image_preview(self):
        """Update the image preview label."""
        if self.image_path and os.path.exists(self.image_path):
            try:
                img = Image.open(self.image_path)
                img = img.resize((80, 80), Image.LANCZOS)
                # Create circular mask
                mask = Image.new("L", (80, 80), 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, 80, 80), fill=255)
                img.putalpha(mask)
                self._photo = ImageTk.PhotoImage(img)
                self.img_label.config(image=self._photo, width=80, height=80)
            except Exception:
                self.img_label.config(text="👤", font=("Segoe UI Emoji", 30),
                                      width=6, height=3)
        else:
            self.img_label.config(text="👤", font=("Segoe UI Emoji", 30),
                                  width=6, height=3)

    def _save(self):
        """Validate and save the contact."""
        name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        company = self.company_entry.get().strip()
        address = self.address_entry.get().strip()
        notes = self.notes_text.get("1.0", "end-1c").strip()

        # Validate name
        if not validate_name(name):
            messagebox.showwarning("Validation", "Name is required.", parent=self)
            self.name_entry.focus_set()
            return

        # Validate email
        if not validate_email(email):
            messagebox.showwarning("Validation", "Invalid email format.", parent=self)
            self.email_entry.focus_set()
            return

        # Collect and validate phones
        phone_numbers = []
        for row, entry in self.phone_entries:
            pval = entry.get().strip()
            if pval:
                if not validate_phone(pval):
                    messagebox.showwarning("Validation", f"Invalid phone: '{pval}'", parent=self)
                    entry.focus_set()
                    return
                phone_numbers.append(PhoneNumber(phone_number=pval))

        # Build contact object
        contact = Contact(
            name=name,
            email=email,
            company=company,
            address=address,
            notes=notes,
            image_path=self.image_path,
            is_favorite=self.fav_var.get(),
            phone_numbers=phone_numbers
        )

        if self.contact:
            # Update existing
            contact.id = self.contact.id
            self.db.update_contact(contact)
        else:
            # Create new
            self.db.create_contact(contact)

        if self.on_save:
            self.on_save()

        self.destroy()
