import os
class NotesAccess:
    def save_encrypted_file(path: str, encrypted_data: bytes):
    # Writes encrypted note data to the specified file path
        with open(path, "wb") as f:
            f.write(encrypted_data)

    # Load encrypted note data from a file

    def load_encrypted_file(path: str):
        # Reads the encrypted contents of a file and returns it as bytes
        if not os.path.exists(path):
            return None
        with open(path, "rb") as f:
            return f.read()

    # Delete a note and its optional .filekey file
    def delete_note_file(path: str):
        # Deletes the note file at the given path
        if os.path.exists(path):
            os.remove(path)

        # If a separate key file exists, remove that too
        key_path = path + ".filekey"
        if os.path.exists(key_path):
            os.remove(key_path)

    # List all available note files in a user's folder

    def list_notes(folder_path: str):
        # Returns a list of note filenames (excluding key files)
        if not os.path.exists(folder_path):
            return []
        return [
            f for f in os.listdir(folder_path)
            if f.endswith(".txt") and not f.endswith(".filekey")
        ]
