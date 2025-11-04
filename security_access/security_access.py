#Created by William Starling (J00709906)
#Handles Security Access such as Password Creation, Verification, and Encryption of documents.

import json
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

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
    
def SaveUsers(users):
    with open("Users.txt", "w", encoding="utf-8") as f:
        for user in users:
            f.write(json.dumps(user) + "\n")