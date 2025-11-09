#Created by William Starling (J00709906)
#Handles Security Access such as Password Creation, Verification, and Encryption of documents.

import base64
import json
import os
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import bcrypt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

'''
Handles creating a password and storing it's hash value.
parameters: id - unique identifier for the user
            password - the password to be hashed and stored
returns: boolean indicating success or failure
'''
def create_password(id: str, password: str) -> bool:
    succeeded = False
    try:
        return succeeded
    except Exception as e:
        raise e

def check_password(id: str, password: str) -> bool:
    correct = False
    try:
        return correct
    except Exception as e:
        raise e
    
def update_password(id: str, old_password: str, new_password: str) -> bool:
    succeeded = False
    try:
        return succeeded
    except Exception as e:
        raise e

def get_encryption(content: str) -> str:
    encrypted_value = ""
    try:
        return encrypted_value
    except Exception as e:
        raise e

def reverse_encryption(encrypted_value: str) -> str:
    content = ""
    try:
        return content
    except Exception as e:
        raise e
    
def save_users(users):
    with open("Users.txt", "w", encoding="utf-8") as f:
        for user in users:
            f.write(json.dumps(user) + "\n")
            
#ORGANIZATION: this is used by both a UI function (CreateAcct) and secure_access function (AddNewUser). 
# unsure how to resolve this and where to place it.
def load_users():
    users = []
    if os.path.exists("Users.txt"):
        with open("Users.txt", "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                users.append(rec)
    return users

#ORGANIZATION: Secure_Access for adding a user / creating password.
def add_new_user(UserName:str,Password:str):
    users = load_users()
    if any(u["username"] == UserName for u in users):
        print("User already exists.")
        return
    
    passBytes = Password.encode("utf-8")
    hashed = bcrypt.hashpw(passBytes, bcrypt.gensalt())
    record = {"username":UserName, "hash":hashed.decode("utf-8"),"maxAttempts":3, "timeoutTime":30,"failedAttempts": 0,"lockoutUntil": 0}
    users.append(record)
    save_users(users)
    
    #ORGANIZATION: secure_access function for checking user credentials.
def check_user(UserName:str,Password:str):
    users = load_users()
    for user in users:
        if user["username"] == UserName:
            # Check if the account is locked
            now = time.time()
            if now >= user.get("lockoutUntil", 0) and user.get("failedAttempts", 0) >= user.get("maxAttempts", 3):
                user["failedAttempts"] = 0
                user["lockoutUntil"] = 0
                save_users(users)

            if now < user.get("lockoutUntil", 0):
                return "LockedOut", user

            # Validate password
            if bcrypt.checkpw(Password.encode("utf-8"), user["hash"].encode("utf-8")):
                # reset fail counter
                user["failedAttempts"] = 0
                user["lockoutUntil"] = 0
                save_users(users)
                return "Valid", user
            else:
                # track failed attempt
                user["failedAttempts"] = user.get("failedAttempts", 0) + 1
                if user["failedAttempts"] >= user.get("maxAttempts", 3):
                    user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                save_users(users)
                return "Blocked", user

    # username not found
    return "Invalid", users

def change_username(new_username: str, user_temp, current_user, accounts_path, users) -> bool:
    oldFolderNamePath = os.path.join(accounts_path, user_temp["username"])
    newFolderNamePath = os.path.join(accounts_path, new_username)
    os.rename(oldFolderNamePath, newFolderNamePath)
    current_user["username"] = new_username
    user_temp["username"] = new_username
    save_users(users)
    return True

#ORGANIZATION: secure_access function for changing password. does not require the original password.
def change_password(new_password: str, users, user_temp) -> bool:
    hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt())
    user_temp["hash"] = hashed.decode("utf-8")
    save_users(users)
    return True

def FolderKey(folder, password):
    keyFile = os.path.join(folder, ".key")

    if not os.path.exists(keyFile):
        folderKey = Fernet.generate_key()
        salt = os.urandom(16)
        kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
        derived_key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        fernet = Fernet(derived_key)
        encryptedFolderKey = fernet.encrypt(folderKey)
        with open(keyFile, "wb") as f:
            f.write(salt + encryptedFolderKey)
    else:
        with open(keyFile, "rb") as f:
            data = f.read()
            salt = data[:16]
            encryptedFolderKey = data[16:]
        kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
        derived_key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        fernet = Fernet(derived_key)
        folderKey = fernet.decrypt(encryptedFolderKey)

    return Fernet(folderKey)

def create_file(new_password, use_separate: bool, acct_path, acct_password, filepath):
    cipher = FolderKey(acct_path, acct_password)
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
        encryptedBlank = fernet.encrypt(b"")
    else:
        # normal encryption with folder key
        encryptedBlank = cipher.encrypt(b"")
        
    return encryptedBlank

def load_file_encryption(file_key_path, account_path, account_password, file_password):
    if os.path.exists(file_key_path):
        salt = open(file_key_path, "rb").read()
        if file_password is None:
            return
        kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
        key = base64.urlsafe_b64encode(kdf.derive(file_password.encode()))
        cipher = Fernet(key)
    else:
        cipher = FolderKey(account_path, account_password)
        
    return cipher

#ORGANIZATION: secure_access function for loading encrypted files.
def load_encrypted_file(path, cipher):
    if not os.path.exists(path):
        return 
    with open(path, "rb") as f:
        encrypted = f.read()
    try:
        decrypted = cipher.decrypt(encrypted)
        return decrypted.decode()
    except Exception:
        return None

#ORGANIZATION: secure_access function for saving encrypted files.
def save_encrypted_file(data, path, cipher):
    encrypted = cipher.encrypt(data.encode())
    with open(path, "wb") as f:
        f.write(encrypted)