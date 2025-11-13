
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

    # Update an existing encrypted note

    def update_encrypted_file(path: str, new_encrypted_data: bytes):
        # Overwrites an existing file with new encrypted content.
        # If the file doesn't exist, it raises an error instead of creating a new one.
        if not os.path.exists(path):
            raise FileNotFoundError(f"Cannot update: file '{path}' does not exist.")
        with open(path, "wb") as f:
            f.write(new_encrypted_data)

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

    # View a specific note file

    def view_note(path: str, cipher):
        # Loads and decrypts a note using the provided Fernet cipher
        if not os.path.exists(path):
            raise FileNotFoundError(f"Note '{path}' not found.")
        with open(path, "rb") as f:
            encrypted_data = f.read()
        try:
            decrypted = cipher.decrypt(encrypted_data)
            return decrypted.decode("utf-8")
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
