import tkinter as tk

from tkinter import simpledialog
from tkinter import messagebox
from tkinter import font
import bcrypt
import os
import json
import base64
import time
import cryptography
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

os.makedirs("Accounts", exist_ok=True)
accountsPath = os.path.join(os.getcwd(), "Accounts")

#Opens main window Sets window title and size
notes = tk.Tk()
notes.title("Encrypted Notes Login")
notes.geometry("1000x600")

def OpenLogin():
    for widget in notes.winfo_children():
        widget.destroy()
    
    LoadLogin()

#login check
#ORGANIZATION: contoller logic method for checking the login credietials. 
# calls CheckUser from secure_access and OpenNotesApp from UI
def LoginCheck():
    User = UserName.get()
    pwd = Passwordbox.get()  # store password before destroying window
    checkedReturn = CheckUser(User, pwd)

    UserName.delete(0, tk.END)
    Passwordbox.delete(0, tk.END)

    if checkedReturn == "Valid":
        notes.withdraw()
        OpenNotesApp(User, pwd)  # pass password to notes app
        #notes.destroy()
    elif checkedReturn == "Locked":
        None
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

#ORGANIZATION: UI for creating a new account.
def CreateAcct():
    newUser:simpledialog
    newPass:simpledialog
    canAdd = False
    users = LoadUsers()

    choosingUser = True
    while choosingUser:
        newUser = simpledialog.askstring("Input", "Enter New Account Name:", parent=notes)
        if newUser not in users:
            break
        else:
            messagebox.showerror("Error", "Invalid Username", parent=notes)

    chooingPassword = True
    while chooingPassword:
        newPass = simpledialog.askstring("Input", "Enter A Password:", parent=notes)
        if newPass is None:
            break

        confPass = simpledialog.askstring("Input", "Confirm Password:", parent=notes)
        if newPass == confPass:
            canAdd = True
            break
        else:   
            messagebox.showerror("Error", "Passwords Do Not Match", parent=notes)
            
    if canAdd:
        AddNewUser(newUser,newPass)

#ORGANIZATION: secure_access function for saving user information.
def SaveUsers(users):
    with open("Users.txt", "w", encoding="utf-8") as f:
        for user in users:
            f.write(json.dumps(user) + "\n")

#ORGANIZATION: Secure_Access for adding a user / creating password.
def AddNewUser(UserName:str,Password:str):
    users = LoadUsers()
    if any(u["username"] == UserName for u in users):
        print("User already exists.")
        return
    
    passBytes = Password.encode("utf-8")
    hashed = bcrypt.hashpw(passBytes, bcrypt.gensalt())
    record = {"username":UserName, "hash":hashed.decode("utf-8"),"maxAttempts":3, "timeoutTime":30,"failedAttempts": 0,"lockoutUntil": 0}
    users.append(record)
    SaveUsers(users)


def ChangeUserDetails(UserName:str,Password:str,MaxAttempts:int,TimeoutTime:int):
    users = LoadUsers()
    for user in users:
        if user["username"] == UserName:
                passBytes = Password.encode("utf-8")
                user["hash"] = bcrypt.hashpw(passBytes, bcrypt.gensalt()).decode("utf-8")
                user["maxAttempts"] = MaxAttempts
                user["timeoutTime"] = TimeoutTime
                break
    passBytes = Password.encode("utf-8")
    hashed = bcrypt.hashpw(passBytes, bcrypt.gensalt())
    record = {"username":UserName, "hash":hashed.decode("utf-8"),"maxAttempts":MaxAttempts, "timeoutTime":TimeoutTime}
    with open("Users.txt", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

#ORGANIZATION: this is used by both a UI function (CreateAcct) and secure_access function (AddNewUser). 
# unsure how to resolve this and where to place it.
def LoadUsers():
    users = []
    if os.path.exists("Users.txt"):
        with open("Users.txt", "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                users.append(rec)
    return users

#ORGANIZATION: secure_access function for checking user credentials.
def CheckUser(UserName:str,Password:str):
    users = LoadUsers()
    for user in users:
        if user["username"] == UserName:
            # Check if the account is locked
            now = time.time()
            if now >= user.get("lockoutUntil", 0) and user.get("failedAttempts", 0) >= user.get("maxAttempts", 3):
                user["failedAttempts"] = 0
                user["lockoutUntil"] = 0
                SaveUsers(users)

            if now < user.get("lockoutUntil", 0):
                remaining = int(user["lockoutUntil"] - now)
                messagebox.showerror("Error", f"Account locked. Try again in {remaining} seconds.")
                return "LockedOut"

            # Validate password
            if bcrypt.checkpw(Password.encode("utf-8"), user["hash"].encode("utf-8")):
                # reset fail counter
                user["failedAttempts"] = 0
                user["lockoutUntil"] = 0
                SaveUsers(users)
                return "Valid"
            else:
                # track failed attempt
                user["failedAttempts"] = user.get("failedAttempts", 0) + 1
                if user["failedAttempts"] >= user.get("maxAttempts", 3):
                    user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                    messagebox.showerror("Error",f"Too many failed attempts. Locked for {user['timeoutTime']} seconds.")
                SaveUsers(users)
                return "Invalid"

    # username not found
    return "Invalid"

#ORGANIZATION: UI method for creating login screen. calls CreateAcct and LoginCheck
def LoadLogin():
    global UserName
    global Passwordbox

    #### Username Label + box
    loginNameFrame = tk.Frame(notes)
    loginNameFrame.pack(pady=20)

    UserNameLabel = tk.Label(loginNameFrame, text="Username", width=15)
    UserNameLabel.pack(side=tk.LEFT, padx=5)

    UserName = tk.Entry(loginNameFrame, width=30)
    UserName.pack(side=tk.LEFT, padx=5)

    #### Password Label + box
    loginPassFrame = tk.Frame(notes)
    loginPassFrame.pack(pady=10)

    PasswordLabel = tk.Label(loginPassFrame, text="Password", width=15)
    PasswordLabel.pack(side=tk.LEFT, padx=5)

    Passwordbox = tk.Entry(loginPassFrame, width=30, show="*")
    Passwordbox.pack(side=tk.LEFT, padx=5)

    # Login Button
    loginButton = tk.Button(notes, text="Login", width=15, command=LoginCheck)
    loginButton.pack(pady=20)

    #### Create Account
    createAccount = tk.Button(notes, text="Create New Account", width=15, command=CreateAcct)
    createAccount.pack(pady=20)

#this method call technically starts the app by opening login screen.
LoadLogin()

#ORGANIZATION: UI method with UI and controller and security logic methods inside.
#Opens new window upon successful login
def OpenNotesApp(AcctName:str, AcctPassword:str):

    afterNotesApp = None 
    currentUser = {"username": AcctName, "password": AcctPassword}
    def getAcctPath():
        return os.path.join(accountsPath, currentUser["username"])
    #create app window
    notesApp = tk.Toplevel(notes)
    notesApp.title("Notes")
    notesApp.geometry("1000x600")

    bigFont = font.Font(family="Helvetica", size=25)

    acctPath = os.path.join(os.getcwd(),accountsPath,AcctName)
    os.makedirs(acctPath, exist_ok=True)

    def onNotesAppClose():
        notesApp.destroy()
        notes.destroy()

    notesApp.protocol("WM_DELETE_WINDOW", onNotesAppClose)

    sort = "Alpha"
    def SetSort(sortby:str):

        nonlocal sort 
        sort = sortby
    
    #ORGANIZATION: this should probably be controller app logic but has UI code
    #creates new file buttons to open and updates for new/deleted ones
    def CheckFiles():
        nonlocal afterNotesApp
        fileList = []
        #removes all avalible buttons for files
        for widget in scrollableFrame.winfo_children():
            widget.destroy()

        #creates new ones for every file with the apropriate name
        for file in os.listdir(getAcctPath()):
            if file.endswith(".filekey") or file.endswith(".key"):
                # Skip this file
                continue
            fileList.append(file)
        if sort == "Alpha":
            fileList.sort()
        if sort == "Recent":
            fileList.sort(key=lambda f: os.path.getmtime(os.path.join(acctPath, f)), reverse=True)
        for file in fileList:
            tk.Button(scrollableFrame, text=file[:-4],font=bigFont,width=20, height=2,command=lambda f=file: OpenNote(acctPath,f,AcctPassword)).pack(side=tk.TOP,pady=2)
        

        #restarts the checkfiles update after a second
        
        afterNotesApp= notesApp.after(1000, CheckFiles)

    #ORGANIZATION: UI, secure_access, notes_access, and some controller logic.
    #function to create a new file
    ######neeed to add only one window open at a time for creating same for settings change
    def CreateFile():
        #SECURITY: this input is note validated/sanitized. neither is file password.
        #popup to get name
        fileName = simpledialog.askstring("Input", "Enter your File name:")
        #check names not just spaces or empty
        if fileName is None:
            return
        elif fileName is fileName.isspace() or fileName == "":
            messagebox.showinfo("Error", "Name Must Not Be Blank",parent=notesApp)
            return
        
        #adds .txt as a requirment
        fileName = fileName + ".txt"

        filePath = os.path.join(acctPath, fileName)

        #deosnt allow the creation of file of same name so it wont overwrite a file
        if os.path.exists(filePath):
            messagebox.showinfo("Error", "File Already Exists",parent=notesApp)
            return
        else:
            useSeparate = messagebox.askyesno("File Password", "Would you like to set a separate password for this file?")

            cipher = FolderKey(acctPath, AcctPassword)
            encryptedBlank = b""
        if useSeparate:
            filePass = simpledialog.askstring("Input", "Enter a file password:", show="*")
            if filePass is None or filePass.strip() == "":
                messagebox.showinfo("Error", "File password cannot be blank.", parent=notesApp)
                return
            conf = simpledialog.askstring("Input", "Confirm file password:", show="*")
            if filePass != conf:
                messagebox.showinfo("Error", "Passwords do not match.", parent=notesApp)
                return

            # derive a Fernet key from password
            salt = os.urandom(16)
            kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
            key = base64.urlsafe_b64encode(kdf.derive(filePass.encode()))
            fernet = Fernet(key)

            # store salt and flag in .filekey
            with open(filePath + ".filekey", "wb") as kf:
                kf.write(salt)
            # encrypt blank file
            encryptedBlank = fernet.encrypt(b"")
        else:
            # normal encryption with folder key
            encryptedBlank = cipher.encrypt(b"")
        
        with open(filePath, "wb") as f:
            f.write(encryptedBlank)
    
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

    creatNoteButton = tk.Button(notesButtonFrame,width=25, text = "Create File",command=lambda: CreateFile())
    creatNoteButton.pack(pady=2)

    ##change settings button
    ChangeUserSettingsButton = tk.Button(notesButtonFrame,width=25, text = "Change Settings",command=lambda: ChangeSettings())
    ChangeUserSettingsButton.pack(pady=2)

    sortByAlpha = tk.Button(notesButtonFrame,width=25, text = "Sort A-Z",command=lambda: SetSort("Alpha"))
    sortByAlpha.pack(pady=2)
    SortByRecent = tk.Button(notesButtonFrame,width=25, text = "Sort Recent",command=lambda: SetSort("Recent"))
    SortByRecent.pack(padx=2)

    #ORGANIZATION: mostly UI stuff, but some things should be in the "save files" module that security_access and notes_access would use.
    def ChangeSettings():
        settings = tk.Tk()
        settings.title("Settings")
        settings.geometry("800x500")
        settingsFrame = tk.Frame(settings)
        settingsFrame.pack(pady=2)


        users = LoadUsers()
        for user in users:
            if user["username"] == AcctName:
                userTemp = user
                break

        changeTimeoutTime = tk.Button(settingsFrame, width=35, text = "Change Failed Login Timeout Time",command=lambda: ChangeTimeoutTimer())
        changeTimeoutTime.pack(pady=2)
        def ChangeTimeoutTimer():
            newTimeout = simpledialog.askinteger("Change Timeout", "Enter new timeout time (in seconds):", parent=settings,minvalue=5, maxvalue=600)
            if newTimeout:
                userTemp["timeoutTime"] = newTimeout
                SaveUsers(users)
                messagebox.showinfo("Success", f"Timeout updated to {newTimeout} seconds.", parent=settings)

        changeLoginTries = tk.Button(settingsFrame, width=35, text = "Change Max Login Tries Before Lockout",command=lambda: ChangeLoginAttempts())
        changeLoginTries.pack(pady=2)
        def ChangeLoginAttempts():
            newMaxAttempts = simpledialog.askinteger("Change Max Attempts", "Enter new Max login attempts:", parent=settings,minvalue=1, maxvalue=10)
            if newMaxAttempts:
                userTemp["maxAttempts"] = newMaxAttempts
                SaveUsers(users)
                messagebox.showinfo("Success", f"Max Attempts updated to {newMaxAttempts}.", parent=settings)

        changeUserName = tk.Button(settingsFrame, width=35, text = "Change Username",command=lambda: ChangeUserName())
        changeUserName.pack(pady=2)
        #ORGANIZATION: should be secure_access for changing the username.
        def ChangeUserName():
            newUserName = simpledialog.askstring("Change UserName", "Enter new Username:", parent=settings)
            if not newUserName:
                messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                return
            if newUserName:
                if any(u["username"] == newUserName for u in users):
                    messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                    return
                oldFolderNamePath = os.path.join(accountsPath, userTemp["username"])
                newFolderNamePath = os.path.join(accountsPath, newUserName)
                os.rename(oldFolderNamePath, newFolderNamePath)
                currentUser["username"] = newUserName
                userTemp["username"] = newUserName
                SaveUsers(users)
                messagebox.showinfo("Success", f"Username changed to {newUserName}.", parent=settings)

        changePassword = tk.Button(settingsFrame, width=35, text = "Change Password",command=lambda: ChangePassword())
        changePassword.pack(pady=2)
        #ORGANIZATION: secure_access logic for changing password. this does not require you to provide previous password.
        def ChangePassword():
            newPassword = simpledialog.askstring("Change Password", "Enter new Password:", parent=settings,show="*")
            if not newPassword:
                messagebox.showinfo("Error", "Password is Invalid.", parent=settings)
                return
            confirmPassword = simpledialog.askstring("Confirm Password", "Confirm Password:", parent=settings,show="*")
            if newPassword != confirmPassword:
                messagebox.showerror("Error", "Passwords do not match.", parent=settings)
                return
            hashed = bcrypt.hashpw(newPassword.encode("utf-8"), bcrypt.gensalt())
            userTemp["hash"] = hashed.decode("utf-8")
            SaveUsers(users)
            messagebox.showinfo("Success", "Password updated successfully.", parent=settings)

        exitButton = tk.Button(settingsFrame, width=25, text = "EXIT",command=lambda: settings.destroy())
        exitButton.pack(pady=2)

    exitToLogin = tk.Button(notesButtonFrame,width=25, text = "Logout",command=lambda: ExitToLogin())
    exitToLogin.pack(pady=2)

    #ORGANIZATION: UI method
    def ExitToLogin():
        nonlocal afterNotesApp
        if afterNotesApp:
            notesApp.after_cancel(afterNotesApp)
            afterNotesApp = None
        notesApp.destroy()
        
        notes.deiconify()

    separatorLine = tk.Frame(notesApp, height=2, bd=1, relief="sunken")
    separatorLine.pack(fill="x", padx=5, pady=5)

    #Notes Display
    notesFrame = tk.Frame(notesApp)
    notesFrame.pack(fill="both", expand=True)

    #scroll gui
    canvas = tk.Canvas(notesFrame)
    scrollbar = tk.Scrollbar(notesFrame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    scrollableFrame = tk.Frame(canvas)
    canvas.create_window((0, 0), window=scrollableFrame, anchor="nw")

    scrollableFrame.bind("<Configure>", OnFrameConfigure)
    canvas.bind("<Enter>", BindMousewheel)
    canvas.bind("<Leave>", UnbindMousewheel)


    #inital run of CheckFiles
    CheckFiles()

#ORGANIZATION: UI method with notes_access logic and secure_access logic inside.
def OpenNote(acctPath,fileName,acctPassword):
    #finds the path of the file by hte name of it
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
    
    ##needed for a potential error handling
    saveAfter = None

    #ORGANIZATION: secure_access function for saving encrypted files.
    def SaveEncryptedFile(data):
        encrypted = cipher.encrypt(data.encode())
        with open(path, "wb") as f:
            f.write(encrypted)

    #ORGANIZATION: secure_access function for loading encrypted files.
    def LoadEncryptedFile():
        if not os.path.exists(path):
            return 
        with open(path, "rb") as f:
            encrypted = f.read()
        try:
            decrypted = cipher.decrypt(encrypted)
            return decrypted.decode()
        except Exception:
            messagebox.showerror("Error", "Incorrect file password")
            return None

    #autosave of the file
    def save():
        nonlocal saveAfter
        SaveEncryptedFile(textbox.get("1.0", tk.END)) 

        #times it to save again after 1 second
        saveAfter = note.after(1000, save)

    #avoids an error with the autosave by cancelling the autosave task
    def OnClose():
        nonlocal saveAfter
        if saveAfter:
            note.after_cancel(saveAfter)
            saveAfter = None
        note.destroy()

    #delete file
    def DeleteFile():
        nonlocal saveAfter
        if saveAfter:
            note.after_cancel(saveAfter)
        os.remove(path)
        if os.path.exists(fileKeyPath):
            os.remove(fileKeyPath)
        note.destroy()

    content = LoadEncryptedFile()
    if content is None:
        return
        
    #create note window
    note = tk.Tk()
    note.title(fileName[:-4])
    note.geometry("1000x600")

    notesFrame = tk.Frame(note)
    notesFrame.pack()
    
    #text box for all the notes stuff
    textbox = tk.Text(note, wrap="word")
    textbox.pack(fill="both", expand=True)
    textbox.insert("1.0", content)
    
    #delete file button
    tk.Button(notesFrame, text = "Delete File",command= lambda : DeleteFile()).pack(pady=2)
    note.protocol("WM_DELETE_WINDOW", OnClose)
    save()
    
# Start the program

notes.mainloop()
