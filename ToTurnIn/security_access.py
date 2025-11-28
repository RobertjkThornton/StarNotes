import base64
import json
import os
import time
import bcrypt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

class Security:
    @staticmethod
    def save_users(users):
        cipher = Security.get_master_key()
        
        # Serialize all users to a single string
        data = ""
        for user in users:
            data += json.dumps(user) + "\n"
        
        # Encrypt and save
        encrypted_data = cipher.encrypt(data.encode("utf-8"))
        with open("Users.txt", "wb") as f:
            f.write(encrypted_data)
    @staticmethod
    def hash_username(username: str) -> str:

        FIXED_SALT = b"AppleString12345"
        salt=FIXED_SALT


        kdf = Scrypt(
            salt=salt,length=32,n=2**14,r=8,p=1)

        #Key based on username
        derived = kdf.derive(username.encode("utf-8"))

        folder = base64.urlsafe_b64encode(derived).decode("utf-8")

        # Optional: shorten folder name
        return folder[:16]

    @staticmethod
    def get_master_key():
        """Get or create the master encryption key for Users.txt."""
        key_file = ".master.key"
        
        if not os.path.exists(key_file):
            # Generate a new master key
            master_key = Fernet.generate_key()
            with open(key_file, "wb") as f:
                f.write(master_key)
            # Make it hidden on Windows (optional, requires pywin32 or ctypes)
            try:
                import ctypes
                ctypes.windll.kernel32.SetFileAttributesW(key_file, 2)  # FILE_ATTRIBUTE_HIDDEN
            except (ImportError, AttributeError, OSError):
                # ctypes not available, not on Windows, or permission denied
                # File will still work, just not hidden
                pass
        else:
            with open(key_file, "rb") as f:
                master_key = f.read()
        
        return Fernet(master_key)

    @staticmethod
    def load_users():
        users = []
        if os.path.exists("Users.txt"):
            cipher = Security.get_master_key()
            with open("Users.txt", "rb") as f:
                encrypted_data = f.read()
            
            if encrypted_data:
                try:
                    decrypted_data = cipher.decrypt(encrypted_data).decode("utf-8")
                    for line in decrypted_data.split("\n"):
                        if not line.strip():
                            continue
                        rec = json.loads(line)
                        users.append(rec)
                except Exception as e:
                    # Decryption failed - could be wrong key, corrupted data, or tampering
                    error_type = type(e).__name__
                    raise RuntimeError(f"Unable to decrypt user database. The file may be corrupted or tampered with. ({error_type}: {str(e)})")
        return users

    #ORGANIZATION: Secure_Access for adding a user / creating password.
    @staticmethod
    def add_new_user(UserName:str,Password:str):
        # load_users may raise RuntimeError if database is corrupted
        # Let it propagate to caller for handling
        users = Security.load_users()
        if any(u["username"] == UserName for u in users):
            print("User already exists.")
            return "UserExists"
        
        pass_bytes = Password.encode("utf-8")
        hashed = bcrypt.hashpw(pass_bytes, bcrypt.gensalt())
        record = {"username":UserName, "hash":hashed.decode("utf-8"),"maxAttempts":3, "timeoutTime":30,"failedAttempts": 0,"lockoutUntil": 0}
        users.append(record)
        Security.save_users(users)
        return "UserAdded"
        
        #ORGANIZATION: secure_access function for checking user credentials.
    @staticmethod
    def verify_password(username: str, password: str, users) -> bool:
        """Verify if the password is correct for the given username."""
        hashed = Security.hash_username(username)
        for user in users:
            if user["username"] == hashed:
                return bcrypt.checkpw(password.encode("utf-8"), user["hash"].encode("utf-8"))
        return False

    @staticmethod    
    def check_user(UserName:str,Password:str):
        # load_users may raise RuntimeError if database is corrupted
        # Let it propagate to caller for handling
        users = Security.load_users()

        hashed = Security.hash_username(UserName)

        for user in users:
            if user["username"] == hashed:
                # Check if the account is locked
                now = time.time()
                if now >= user.get("lockoutUntil", 0) and user.get("failedAttempts", 0) >= user.get("maxAttempts", 3):
                    user["failedAttempts"] = 0
                    user["lockoutUntil"] = 0
                    Security.save_users(users)

                if now < user.get("lockoutUntil", 0):
                    return "LockedOut", user

                # Validate password
                if Security.verify_password(UserName, Password, users):
                    # reset fail counter
                    user["failedAttempts"] = 0
                    user["lockoutUntil"] = 0
                    Security.save_users(users)
                    return "Valid", user
                else:
                    # track failed attempt
                    user["failedAttempts"] = user.get("failedAttempts", 0) + 1
                    if user["failedAttempts"] >= user.get("maxAttempts", 3):
                        user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                    Security.save_users(users)
                    return "Blocked", user

        # username not found
        return "Invalid", users
    
    @staticmethod
    def change_username(new_username: str, current_user, user_temp, accounts_path, users):

        old_hashed = user_temp["username"] 
        new_hashed = Security.hash_username(new_username)

        old_folder_name_path = os.path.join(accounts_path, old_hashed)
        new_folder_name_path = os.path.join(accounts_path, new_hashed)

        if os.path.exists(old_folder_name_path):
            os.rename(old_folder_name_path, new_folder_name_path)

        user_temp["username"] = new_hashed
        current_user["username"] = new_username
        

        Security.save_users(users)
        
        return new_folder_name_path, current_user, user_temp  #, user_temp FIXME: testing to see if user_temp can be removed

    #ORGANIZATION: secure_access function for changing password. Requires the original password for verification.
    @staticmethod
    def change_password(old_password: str, new_password: str, users, user_temp, username: str, account_path: str) -> bool:
        # Verify the old password is correct
        if not Security.verify_password(username, old_password, users):
            return False
        
        # Re-encrypt files with the new password
        Security.reencrypt_files_after_password_change(account_path, old_password, new_password)
        
        # Update the password hash
        hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt())
        user_temp["hash"] = hashed.decode("utf-8")
        Security.save_users(users)
        return True
    
    @staticmethod
    def reencrypt_files_after_password_change(account_path: str, old_password: str, new_password: str):
        """Re-encrypt all files without separate passwords when account password changes."""
        if not os.path.exists(account_path):
            return
        
        key_file = os.path.join(account_path, ".key")
        
        # Load the existing folder key using the old password
        if not os.path.exists(key_file):
            return  # No key file exists, nothing to re-encrypt
        
        with open(key_file, "rb") as f:
            data = f.read()
            salt = data[:16]
            encrypted_folder_key = data[16:]
        
        # Decrypt the folder key with the old password
        kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
        old_derived_key = base64.urlsafe_b64encode(kdf.derive(old_password.encode()))
        old_fernet = Fernet(old_derived_key)
        folder_key = old_fernet.decrypt(encrypted_folder_key)
        
        # Re-encrypt the folder key with the new password
        new_salt = os.urandom(16)
        new_kdf = Scrypt(salt=new_salt, length=32, n=2**14, r=8, p=1)
        new_derived_key = base64.urlsafe_b64encode(new_kdf.derive(new_password.encode()))
        new_fernet = Fernet(new_derived_key)
        new_encrypted_folder_key = new_fernet.encrypt(folder_key)
        
        # Save the re-encrypted folder key
        with open(key_file, "wb") as f:
            f.write(new_salt + new_encrypted_folder_key)
        
        # Note: The actual file contents don't need to be re-encrypted because they're
        # encrypted with the folder key, which remains the same. Only the .key file
        # itself needs to be re-encrypted with the new password.
    
    @staticmethod
    def folder_key(folder, password):
        key_file = os.path.join(folder, ".key")

        if not os.path.exists(key_file):
            folderKey = Fernet.generate_key()
            salt = os.urandom(16)
            kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
            derived_key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
            fernet = Fernet(derived_key)
            encrypted_folder_key = fernet.encrypt(folderKey)
            with open(key_file, "wb") as f:
                f.write(salt + encrypted_folder_key)
        else:
            with open(key_file, "rb") as f:
                data = f.read()
                salt = data[:16]
                encrypted_folder_key = data[16:]
            kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
            derived_key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
            fernet = Fernet(derived_key)
            folderKey = fernet.decrypt(encrypted_folder_key)

        return Fernet(folderKey)
    
    @staticmethod
    def create_file(new_password, use_separate: bool, acct_path, acct_password, filepath):
        cipher = Security.folder_key(acct_path, acct_password)
        if use_separate:

            # derive a Fernet key from password
            salt = os.urandom(16)
            kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
            key = base64.urlsafe_b64encode(kdf.derive(new_password.encode()))
            fernet = Fernet(key)

            # store salt and flag in .filekey
            with open(filepath + ".filekey", "wb") as kf:
                kf.write(salt)
            # encrypt blank file
            encrypted_blank = fernet.encrypt(b"")
        else:
            # normal encryption with folder key
            encrypted_blank = cipher.encrypt(b"")
            
        return encrypted_blank

    @staticmethod
    def load_file_encryption(file_key_path, account_path, account_password, file_password):
        if os.path.exists(file_key_path):
            salt = open(file_key_path, "rb").read()
            if file_password is None:
                return
            kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
            key = base64.urlsafe_b64encode(kdf.derive(file_password.encode()))
            cipher = Fernet(key)
        else:
            cipher = Security.folder_key(account_path, account_password)
            
        return cipher
        
        #ORGANIZATION: secure_access function for loading encrypted files.
    @staticmethod
    def load_encrypted_file(encryption, cipher):
        try:
            decrypted = cipher.decrypt(encryption)
            return decrypted.decode()
        except Exception:
            test = ("this is a test. If you see this when reviewing, let me know.")
            return None
    
    @staticmethod
    def save_encrypted_file(data, cipher):
        encrypted = cipher.encrypt(data.encode())
        return encrypted
