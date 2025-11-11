# NotesApp.py
# Main UI and logic for Encrypted Notes Application
# Integrates secure_access (authentication) and notes_access (file I/O)

import tkinter as tk
from tkinter import simpledialog, messagebox, font
import bcrypt
import os
import json
import base64
import time
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from notes_access import NotesAccess  # ✅ NEW MODULE IMPORT

os.makedirs("Accounts", exist_ok=True)
accountsPath = os.path.join(os.getcwd(), "Accounts")

# Opens main window
notes = tk.Tk()
notes.title("Encrypted Notes Login")
notes.geometry("1000x600")


def OpenLogin():
    for widget in notes.winfo_children():
        widget.destroy()
    LoadLogin()


# --------------------------------------------------------
# LOGIN + ACCOUNT MANAGEMENT
# --------------------------------------------------------

def LoginCheck():
    User = UserName.get()
    pwd = Passwordbox.get()
    checkedReturn = CheckUser(User, pwd)

    UserName.delete(0, tk.END)
    Passwordbox.delete(0, tk.END)

    if checkedReturn == "Valid":
        notes.withdraw()
        OpenNotesApp(User, pwd)
    elif checkedReturn == "Invalid":
        messagebox.showerror("Error", "Invalid Username Or Password", parent=notes)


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


def CreateAcct():
    newUser = simpledialog.askstring("Input", "Enter New Account Name:", parent=notes)
    if newUser is None:
        return
    users = LoadUsers()

    if any(u["username"] == newUser for u in users):
        messagebox.showerror("Error", "Username already exists.", parent=notes)
        return

    newPass = simpledialog.askstring("Input", "Enter A Password:", parent=notes, show="*")
    if not newPass:
        return
    confPass = simpledialog.askstring("Input", "Confirm Password:", parent=notes, show="*")
    if newPass != confPass:
        messagebox.showerror("Error", "Passwords Do Not Match", parent=notes)
        return

    AddNewUser(newUser, newPass)


def SaveUsers(users):
    with open("Users.txt", "w", encoding="utf-8") as f:
        for user in users:
            f.write(json.dumps(user) + "\n")


def AddNewUser(UserName: str, Password: str):
    users = LoadUsers()
    passBytes = Password.encode("utf-8")
    hashed = bcrypt.hashpw(passBytes, bcrypt.gensalt())
    record = {
        "username": UserName,
        "hash": hashed.decode("utf-8"),
        "maxAttempts": 3,
        "timeoutTime": 30,
        "failedAttempts": 0,
        "lockoutUntil": 0,
    }
    users.append(record)
    SaveUsers(users)


def LoadUsers():
    users = []
    if os.path.exists("Users.txt"):
        with open("Users.txt", "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                users.append(json.loads(line))
    return users


def CheckUser(UserName: str, Password: str):
    users = LoadUsers()
    for user in users:
        if user["username"] == UserName:
            now = time.time()
            if now < user.get("lockoutUntil", 0):
                remaining = int(user["lockoutUntil"] - now)
                messagebox.showerror("Error", f"Locked. Try again in {remaining}s.")
                return "Locked"

            if bcrypt.checkpw(Password.encode("utf-8"), user["hash"].encode("utf-8")):
                user["failedAttempts"] = 0
                user["lockoutUntil"] = 0
                SaveUsers(users)
                return "Valid"
            else:
                user["failedAttempts"] += 1
                if user["failedAttempts"] >= user.get("maxAttempts", 3):
                    user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                SaveUsers(users)
                return "Invalid"
    return "Invalid"


def LoadLogin():
    global UserName, Passwordbox

    loginNameFrame = tk.Frame(notes)
    loginNameFrame.pack(pady=20)

    tk.Label(loginNameFrame, text="Username", width=15).pack(side=tk.LEFT, padx=5)
    UserName = tk.Entry(loginNameFrame, width=30)
    UserName.pack(side=tk.LEFT, padx=5)

    loginPassFrame = tk.Frame(notes)
    loginPassFrame.pack(pady=10)

    tk.Label(loginPassFrame, text="Password", width=15).pack(side=tk.LEFT, padx=5)
    Passwordbox = tk.Entry(loginPassFrame, width=30, show="*")
    Passwordbox.pack(side=tk.LEFT, padx=5)

    tk.Button(notes, text="Login", width=15, command=LoginCheck).pack(pady=20)
    tk.Button(notes, text="Create New Account", width=15, command=CreateAcct).pack(pady=20)


LoadLogin()


# --------------------------------------------------------
# NOTES APPLICATION WINDOW
# --------------------------------------------------------

def OpenNotesApp(AcctName: str, AcctPassword: str):
    afterNotesApp = None
    acctPath = os.path.join(accountsPath, AcctName)
    os.makedirs(acctPath, exist_ok=True)

    notesApp = tk.Toplevel(notes)
    notesApp.title("Notes")
    notesApp.geometry("1000x600")

    bigFont = font.Font(family="Helvetica", size=25)

    sort = "Alpha"

    def SetSort(by):
        nonlocal sort
        sort = by

    def CheckFiles():
        nonlocal afterNotesApp
        for widget in scrollableFrame.winfo_children():
            widget.destroy()

        note_files = NotesAccess.list_notes(acctPath)

        if sort == "Alpha":
            note_files.sort()
        elif sort == "Recent":
            note_files.sort(key=lambda f: os.path.getmtime(os.path.join(acctPath, f)), reverse=True)

        for file in note_files:
            tk.Button(
                scrollableFrame,
                text=file[:-4],
                font=bigFont,
                width=20,
                height=2,
                command=lambda f=file: OpenNote(acctPath, f, AcctPassword),
            ).pack(side=tk.TOP, pady=2)

        afterNotesApp = notesApp.after(1000, CheckFiles)

    def CreateFile():
        fileName = simpledialog.askstring("Input", "Enter file name:", parent=notesApp)
        if not fileName or fileName.strip() == "":
            messagebox.showinfo("Error", "Invalid file name", parent=notesApp)
            return

        filePath = os.path.join(acctPath, fileName + ".txt")
        if os.path.exists(filePath):
            messagebox.showinfo("Error", "File Already Exists", parent=notesApp)
            return

        cipher = FolderKey(acctPath, AcctPassword)
        encryptedBlank = cipher.encrypt(b"")
        NotesAccess.save_encrypted_file(filePath, encryptedBlank)

    notesButtonFrame = tk.Frame(notesApp)
    notesButtonFrame.pack(pady=5)
    tk.Button(notesButtonFrame, text="Create File", width=25, command=CreateFile).pack(pady=2)

    sortByAlpha = tk.Button(notesButtonFrame, text="Sort A-Z", width=25, command=lambda: SetSort("Alpha"))
    sortByAlpha.pack(pady=2)
    sortByRecent = tk.Button(notesButtonFrame, text="Sort Recent", width=25, command=lambda: SetSort("Recent"))
    sortByRecent.pack(pady=2)

    separatorLine = tk.Frame(notesApp, height=2, bd=1, relief="sunken")
    separatorLine.pack(fill="x", padx=5, pady=5)

    notesFrame = tk.Frame(notesApp)
    notesFrame.pack(fill="both", expand=True)

    canvas = tk.Canvas(notesFrame)
    scrollbar = tk.Scrollbar(notesFrame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    scrollableFrame = tk.Frame(canvas)
    canvas.create_window((0, 0), window=scrollableFrame, anchor="nw")

    def OnFrameConfigure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    scrollableFrame.bind("<Configure>", OnFrameConfigure)

    CheckFiles()


# --------------------------------------------------------
# OPEN NOTE WINDOW
# --------------------------------------------------------

def OpenNote(acctPath, fileName, acctPassword):
    path = os.path.join(acctPath, fileName)
    fileKeyPath = path + ".filekey"
    cipher = None

    if os.path.exists(fileKeyPath):
        salt = open(fileKeyPath, "rb").read()
        filePass = simpledialog.askstring("Input", "Enter file password:", show="*")
        if filePass is None:
            return
        kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
        key = base64.urlsafe_b64encode(kdf.derive(filePass.encode()))
        cipher = Fernet(key)
    else:
        cipher = FolderKey(acctPath, acctPassword)

    saveAfter = None

    def SaveEncryptedFile(data):
        encrypted = cipher.encrypt(data.encode())
        NotesAccess.save_encrypted_file(path, encrypted)

    def LoadEncryptedFile():
        encrypted = NotesAccess.load_encrypted_file(path)
        if not encrypted:
            return None
        try:
            decrypted = cipher.decrypt(encrypted)
            return decrypted.decode()
        except Exception:
            messagebox.showerror("Error", "Incorrect file password")
            return None

    def DeleteFile():
        NotesAccess.delete_note_file(path)
        note.destroy()

    content = LoadEncryptedFile()
    if content is None:
        return

    note = tk.Toplevel()
    note.title(fileName[:-4])
    note.geometry("1000x600")

    notesFrame = tk.Frame(note)
    notesFrame.pack()

    textbox = tk.Text(note, wrap="word")
    textbox.pack(fill="both", expand=True)
    textbox.insert("1.0", content)

    tk.Button(notesFrame, text="Delete File", command=DeleteFile).pack(pady=2)

    def save():
        nonlocal saveAfter
        SaveEncryptedFile(textbox.get("1.0", tk.END))
        saveAfter = note.after(1000, save)

    def OnClose():
        nonlocal saveAfter
        if saveAfter:
            note.after_cancel(saveAfter)
            saveAfter = None
        note.destroy()

    note.protocol("WM_DELETE_WINDOW", OnClose)
    save()


# --------------------------------------------------------
# Start Application
# --------------------------------------------------------
notes.mainloop()
