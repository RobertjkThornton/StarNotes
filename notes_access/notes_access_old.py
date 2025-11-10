# notes_access.py
# Handles saving, loading, and listing notes using a JSON file.

import os
import json
from datetime import datetime

class NotesAccess:

    # This class provides simple methods to manage notes stored locally.

    def __init__(self, file_path="notes.json"):
        # Initialize the NotesAccess class.
        # file_path: Path to the JSON file used for storing notes.
        self.file_path = file_path

        # Creates file if it doesn't exist
        if not os.path.exists(self.file_path):
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump({}, f)

    def _load_all(self):
        # Read all notes from the JSON file.
        # Returns a dictionary of all notes.
        with open(self.file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_all(self, data):
        # Write all notes back to the JSON file.
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def save(self, note_id, data):
        # Save or update a note or record.
        # note_id: Unique ID for the note.
        all_notes = self._load_all()
        data["last_updated"] = datetime.now().isoformat()
        all_notes[note_id] = data
        self._save_all(all_notes)

    def load(self, note_id):
        # Load a note by its ID.
        # Returns the note data as a dictionary, or None if not found.
        all_notes = self._load_all()
        return all_notes.get(note_id)

    def delete(self, note_id):
        # Delete a note by its ID.
        # note_id: Unique ID for the note to delete.
        all_notes = self._load_all()
        if note_id in all_notes:
            del all_notes[note_id]
            self._save_all(all_notes)

    def list_ids(self):
        # List all stored note IDs.
        # Returns a list of all stored note IDs.
        all_notes = self._load_all()
        return list(all_notes.keys())
