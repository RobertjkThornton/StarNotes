#Created by Robby Thornton(J00717042), Reeshi Ghosal (J00687363), William Starling (J00709906)

import tkinter as tk
from tkinter import simpledialog, messagebox, font
import bcrypt
import os
import json
import base64
import time
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

class NoteGui:
    def __init__(self):
            os.makedirs("Accounts", exist_ok=True)
            self.accounts_path = os.path.join(os.getcwd(), "Accounts")

            # Main window
            self.notes = tk.Tk()
            self.notes.title("Encrypted Notes Login")
            self.notes.geometry("1000x600")

            self.UserName = None
            self.Passwordbox = None

            self.LoadLogin()

            self.notes.mainloop()
    

    # --------------------------------------------------------
    # LOGIN + ACCOUNT MANAGEMENT
    # --------------------------------------------------------

    #checks users login information
    def LoginCheck(self):
        User = UserName.get()
        pwd = Passwordbox.get()  # store password before destroying window
        checkedReturn = self.check_user_ui(User, pwd)

        UserName.delete(0, tk.END)
        Passwordbox.delete(0, tk.END)   

        if checkedReturn == "Valid":
            self.notes.withdraw()
            self.OpenNotesApp(User, pwd)
        elif checkedReturn == "Invalid":
            messagebox.showerror("Error", "Invalid Username Or Password", parent=self.notes)

    #Key for Files inside a folder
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

    #UI for creating a new account.
    def CreateAcct(self):
        newUser:simpledialog
        newPass:simpledialog
        canAdd = False
        users = security_access.load_users()

        choosingUser = True
        while choosingUser:
            newUser = simpledialog.askstring("Input", "Enter New Account Name:", parent=self.notes)
            if newUser not in users:
                break
            else:
                messagebox.showerror("Error", "Invalid Username", parent=self.notes)

        chooingPassword = True
        while chooingPassword:
            newPass = simpledialog.askstring("Input", "Enter A Password:", parent=self.notes)
            if newPass is None:
                break

            confPass = simpledialog.askstring("Input", "Confirm Password:", parent=self.notes)
            if newPass == confPass:
                canAdd = True
                break
            else:   
                messagebox.showerror("Error", "Passwords Do Not Match", parent=self.notes)
                
        if canAdd:
            security_access.add_new_user(newUser,newPass)

    #UI function for checking user credentials.
    def check_user_ui(self,UserName:str,Password:str):
        checked_account, user = security_access.check_user(UserName, Password)
        now = time.time()
        if checked_account == "LockedOut":
            remaining = int(user["lockoutUntil"] - now)
            messagebox.showerror("Error", f"Account locked. Try again in {remaining} seconds.")
            return "LockedOut"
        elif checked_account == "Valid":
            return "Valid"
        elif checked_account == "Blocked":
            if user["failedAttempts"] >= user.get("maxAttempts", 3):
                user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                messagebox.showerror("Error",f"Too many failed attempts. Locked for {user['timeoutTime']} seconds.")
            return "Invalid"
        else:
            return "Invalid"

    #
    def LoadLogin(self):
        global UserName, Passwordbox

        loginNameFrame = tk.Frame(self.notes)
        loginNameFrame.pack(pady=20)

        tk.Label(loginNameFrame, text="Username", width=15).pack(side=tk.LEFT, padx=5)
        UserName = tk.Entry(loginNameFrame, width=30)
        UserName.pack(side=tk.LEFT, padx=5)

        loginPassFrame = tk.Frame(self.notes)
        loginPassFrame.pack(pady=10)

        tk.Label(loginPassFrame, text="Password", width=15).pack(side=tk.LEFT, padx=5)
        Passwordbox = tk.Entry(loginPassFrame, width=30, show="*")
        Passwordbox.pack(side=tk.LEFT, padx=5)

        tk.Button(self.notes, text="Login", width=15, command=self.LoginCheck).pack(pady=20)
        tk.Button(self.notes, text="Create New Account", width=15, command=self.CreateAcct).pack(pady=20)


    #ORGANIZATION: UI method with UI and controller and security logic methods inside.
    #Opens new window upon successful login
    def OpenNotesApp(self,AcctName:str, AcctPassword:str):

        afterNotesApp = None 
        current_user = {"username": AcctName, "password": AcctPassword}
        
        #create app window
        notesApp = tk.Toplevel(self.notes)
        notesApp.title("Notes")
        notesApp.geometry("1000x600")

        bigFont = font.Font(family="Helvetica", size=25)

        acctPath = os.path.join(os.getcwd(),self.accounts_path,AcctName)
        os.makedirs(acctPath, exist_ok=True)

        def onNotesAppClose():
            notesApp.destroy()
            self.notes.destroy()

        notesApp.protocol("WM_DELETE_WINDOW", onNotesAppClose)

        sort = "Alpha"

        def SetSort(by):
            nonlocal sort
            sort = by

        def CheckFiles():
            nonlocal afterNotesApp
            afterNotesApp = None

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
                    command=lambda f=file: self.OpenNote(acctPath, f, AcctPassword),
                ).pack(side=tk.TOP, pady=2)

            afterNotesApp = notesApp.after(1000, CheckFiles)

        def CreateFile():
            fileName = simpledialog.askstring("Input", "Enter file name:", parent=notesApp)
            if not fileName or fileName.strip() == "":
                messagebox.showinfo("Error", "Invalid file name", parent=notesApp)
                return

            filepath = os.path.join(acctPath, fileName + ".txt")
            if os.path.exists(filepath):
                messagebox.showinfo("Error", "File Already Exists", parent=notesApp)
                return
            
            useSeparate = messagebox.askyesno("File Password", "Would you like to set a separate password for this file?")

            new_password = ""
            if useSeparate:
                new_password = simpledialog.askstring("Input", "Enter a file password:", show="*")
                if new_password is None or new_password.strip() == "":
                    messagebox.showinfo("Error", "File password cannot be blank.", parent=notesApp)
                    return
                conf = simpledialog.askstring("Input", "Confirm file password:", show="*")
                if new_password != conf:
                    messagebox.showinfo("Error", "Passwords do not match.", parent=notesApp)
                    return

            encryptedBlank = security_access.create_file(new_password, useSeparate, acctPath, AcctPassword, filepath)

            NotesAccess. save_encrypted_file(filepath, encryptedBlank)
        
        #scroll control
        def OnScroll(event):
            if scrollableFrame.winfo_reqheight() > canvas.winfo_height(): #only scrolls if the amount is bigger than window height
                if event.num == 4 or event.delta > 0:
                    canvas.yview_scroll(-1, "units")
                elif event.num == 5 or event.delta < 0:
                    canvas.yview_scroll(1, "units")
        
        #the clickable scroll bar
        def OnFrameConfigure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        #sets mouse wheel to scroll if on within anywhere on the window
        def BindMousewheel(event):
            canvas.bind_all("<MouseWheel>", OnScroll)

        #undoes the mouse bind
        def UnbindMousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        

        ##new notes button
        notesButtonFrame = tk.Frame(notesApp)
        notesButtonFrame.pack(pady=5)
        tk.Button(notesButtonFrame, text="Create File", width=25, command=CreateFile).pack(pady=2)
        
        ##change settings button
        ChangeUserSettingsButton = tk.Button(notesButtonFrame,width=25, text = "Change Settings",command=lambda: ChangeSettings())
        ChangeUserSettingsButton.pack(pady=2)

        sortByAlpha = tk.Button(notesButtonFrame, text="Sort A-Z", width=25, command=lambda: SetSort("Alpha"))
        sortByAlpha.pack(pady=2)
        SortByRecent = tk.Button(notesButtonFrame,width=25, text = "Sort Recent",command=lambda: SetSort("Recent"))
        SortByRecent.pack(padx=2)

        #ORGANIZATION: mostly UI stuff, but some things should be in the "save files" module that security_access and notes_access would use.
        def ChangeSettings(self):
            settings = tk.Tk()
            settings.title("Settings")
            settings.geometry("800x500")
            settingsFrame = tk.Frame(settings)
            settingsFrame.pack(pady=2)


            users = security_access.load_users()
            for user in users:
                if user["username"] == AcctName:
                    user_temp = user
                    break

            changeTimeoutTime = tk.Button(settingsFrame, width=35, text = "Change Failed Login Timeout Time",command=lambda: ChangeTimeoutTimer())
            changeTimeoutTime.pack(pady=2)
            def ChangeTimeoutTimer():
                newTimeout = simpledialog.askinteger("Change Timeout", "Enter new timeout time (in seconds):", parent=settings,minvalue=5, maxvalue=600)
                if newTimeout:
                    user_temp["timeoutTime"] = newTimeout
                    security_access.save_users(users)
                    messagebox.showinfo("Success", f"Timeout updated to {newTimeout} seconds.", parent=settings)

            changeLoginTries = tk.Button(settingsFrame, width=35, text = "Change Max Login Tries Before Lockout",command=lambda: ChangeLoginAttempts())
            changeLoginTries.pack(pady=2)
            def ChangeLoginAttempts():
                newMaxAttempts = simpledialog.askinteger("Change Max Attempts", "Enter new Max login attempts:", parent=settings,minvalue=1, maxvalue=10)
                if newMaxAttempts:
                    user_temp["maxAttempts"] = newMaxAttempts
                    security_access.save_users(users)
                    messagebox.showinfo("Success", f"Max Attempts updated to {newMaxAttempts}.", parent=settings)

            changeUserName = tk.Button(settingsFrame, width=35, text = "Change Username",command=lambda: change_username_ui())
            changeUserName.pack(pady=2)
            #ORGANIZATION: UI and controller logic for changing username.
            def change_username_ui():
                new_username = simpledialog.askstring("Change UserName", "Enter new Username:", parent=settings)
                if not new_username:
                    messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                    return
                if new_username:
                    if any(u["username"] == new_username for u in users):
                        messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                        return
                    nonlocal acctPath
                    acctPath = security_access.change_username(new_username, user_temp, current_user, self.accounts_path, users)
                    messagebox.showinfo("Success", f"Username changed to {new_username}.", parent=settings)
                    
                    
            changePassword = tk.Button(settingsFrame, width=35, text = "Change Password",command=lambda: change_password_ui())
            changePassword.pack(pady=2)
            
            #ORGANIZATION: UI and controller logic for changing password.
            def change_password_ui():
                new_password = simpledialog.askstring("Change Password", "Enter new Password:", parent=settings,show="*")
                if not new_password:
                    messagebox.showinfo("Error", "Password is Invalid.", parent=settings)
                    return
                confirmPassword = simpledialog.askstring("Confirm Password", "Confirm Password:", parent=settings,show="*")
                if new_password != confirmPassword:
                    messagebox.showerror("Error", "Passwords do not match.", parent=settings)
                    return
                security_access.change_password(new_password, users, user_temp)
                messagebox.showinfo("Success", "Password updated successfully.", parent=settings)

            exitButton = tk.Button(settingsFrame, width=25, text = "EXIT",command=lambda: settings.destroy())
            exitButton.pack(pady=2)

        exitToLogin = tk.Button(notesButtonFrame,width=25, text = "Logout",command=lambda: ExitToLogin())
        exitToLogin.pack(pady=2)

        #ORGANIZATION: UI method
        def ExitToLogin(self):
            nonlocal afterNotesApp
            if afterNotesApp:
                notesApp.after_cancel(afterNotesApp)
                afterNotesApp = None
            notesApp.destroy()
            
            self.notes.deiconify()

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


        canvas.bind("<Enter>", BindMousewheel)
        canvas.bind("<Leave>", UnbindMousewheel)

        CheckFiles()

    #ORGANIZATION: UI method with notes_access logic and secure_access logic inside.
    def OpenNote(self,account_path,fileName,account_password):
        #finds the path of the file by hte name of it
        path = os.path.join(account_path, fileName)
        file_key_path = path + ".filekey"
        cipher = None

        file_password = None
        if os.path.exists(file_key_path):
            salt = open(file_key_path, "rb").read()
            file_password = simpledialog.askstring("Input", "Enter file password:", show="*")
            
        cipher = security_access.load_file_encryption(file_key_path, account_path, account_password, file_password)
        
        ##needed for a potential error handling
        saveAfter = None

        def SaveEncryptedFile(data):
            encrypted = security_access.save_encrypted_file(data, cipher)
            NotesAccess.save_encrypted_file(path, encrypted)

        def LoadEncryptedFile():
            encrypted = NotesAccess.load_encrypted_file(path)
            if not encrypted:
                return None
            try:
                decrypted = security_access.load_encrypted_file(encrypted, cipher)
                return decrypted
            except Exception:
                messagebox.showerror("Error", "Incorrect file password")
                return None

        def DeleteFile():
            NotesAccess.delete_note_file(path)
            note.destroy()

        content = LoadEncryptedFile()
        if content is None:
            messagebox.showerror("Error", "Incorrect file password")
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
            
class security_access:
    @staticmethod
    def save_users(users):
        with open("Users.txt", "w", encoding="utf-8") as f:
            for user in users:
                f.write(json.dumps(user) + "\n")
                
    #ORGANIZATION: this is used by both a UI function (CreateAcct) and secure_access function (AddNewUser). 
    # unsure how to resolve this and where to place it.
    @staticmethod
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
    @staticmethod
    def add_new_user(UserName:str,Password:str):
        users = security_access.load_users()
        if any(u["username"] == UserName for u in users):
            print("User already exists.")
            return
        
        passBytes = Password.encode("utf-8")
        hashed = bcrypt.hashpw(passBytes, bcrypt.gensalt())
        record = {"username":UserName, "hash":hashed.decode("utf-8"),"maxAttempts":3, "timeoutTime":30,"failedAttempts": 0,"lockoutUntil": 0}
        users.append(record)
        security_access.save_users(users)
        
        #ORGANIZATION: secure_access function for checking user credentials.
    @staticmethod    
    def check_user(UserName:str,Password:str):
        users = security_access.load_users()
        for user in users:
            if user["username"] == UserName:
                # Check if the account is locked
                now = time.time()
                if now >= user.get("lockoutUntil", 0) and user.get("failedAttempts", 0) >= user.get("maxAttempts", 3):
                    user["failedAttempts"] = 0
                    user["lockoutUntil"] = 0
                    security_access.save_users(users)

                if now < user.get("lockoutUntil", 0):
                    return "LockedOut", user

                # Validate password
                if bcrypt.checkpw(Password.encode("utf-8"), user["hash"].encode("utf-8")):
                    # reset fail counter
                    user["failedAttempts"] = 0
                    user["lockoutUntil"] = 0
                    security_access.save_users(users)
                    return "Valid", user
                else:
                    # track failed attempt
                    user["failedAttempts"] = user.get("failedAttempts", 0) + 1
                    if user["failedAttempts"] >= user.get("maxAttempts", 3):
                        user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                    security_access.save_users(users)
                    return "Blocked", user

        # username not found
        return "Invalid", users
    @staticmethod
    def change_username(new_username: str, user_temp, current_user, accounts_path, users):
        oldFolderNamePath = os.path.join(accounts_path, user_temp["username"])
        newFolderNamePath = os.path.join(accounts_path, new_username)
        os.rename(oldFolderNamePath, newFolderNamePath)
        current_user["username"] = new_username
        user_temp["username"] = new_username
        security_access.save_users(users)
        return newFolderNamePath

    #ORGANIZATION: secure_access function for changing password. does not require the original password.
    @staticmethod
    def change_password(new_password: str, users, user_temp) -> bool:
        hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt())
        user_temp["hash"] = hashed.decode("utf-8")
        security_access.save_users(users)
        return True
    
    @staticmethod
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
    
    @staticmethod
    def create_file(new_password, use_separate: bool, acct_path, acct_password, filepath):
        cipher = security_access.FolderKey(acct_path, acct_password)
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
            cipher = security_access.FolderKey(account_path, account_password)
            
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

app = NoteGui()
