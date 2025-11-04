#Created by William Starling (J00709906)
#Handles Security Access such as Password Creation, Verification, and Encryption of documents.

import json
import os
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import bcrypt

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