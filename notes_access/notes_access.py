# notes_access.py
# Generalized notes and data manager for the Star Notes app.
# Can store notes, password hashes, or any data associated with an ID.

import sqlite3
import json
from datetime import datetime

class NotesAccess:
   #Handles saving, loading, and listing note data or other info by ID.

    def __init__(self, db_path="star_notes.db"):
        self.db_path = db_path
        self._make_table()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _make_table(self):
        #Create the main notes table if it doesn't exist yet.
        with self._connect() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS notes (
                    id TEXT PRIMARY KEY,
                    data TEXT,
                    last_updated TEXT
                )
            ''')

    def save_note(self, note_id, data):
        now = datetime.now().isoformat()
        data_json = json.dumps(data)
        with self._connect() as conn:
            conn.execute('''
                INSERT INTO notes (id, data, last_updated)
                VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    data = excluded.data,
                    last_updated = excluded.last_updated
            ''', (note_id, data_json, now))

    def load_note(self, note_id):
        #Load and return a note or record by ID as a Python dictionary.
        with self._connect() as conn:
            cursor = conn.execute('SELECT data FROM notes WHERE id = ?', (note_id,))
            row = cursor.fetchone()
            if row:
                return json.loads(row[0])
            return None

    def delete_note(self, note_id):
        #Delete a note or record by its ID.
        with self._connect() as conn:
            conn.execute('DELETE FROM notes WHERE id = ?', (note_id,))

    def list_notes(self):
        #Return a list of all note IDs stored in the database.
        with self._connect() as conn:
            cursor = conn.execute('SELECT id FROM notes')
            return [r[0] for r in cursor.fetchall()]
