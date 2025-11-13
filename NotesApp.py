#Created by Robby Thornton(J00717042), Reeshi Ghosal (J00687363), William Starling (J00709906), Jack Mason (J00706241) 

import tkinter as tk
from tkinter import simpledialog, messagebox, font
import os
import base64
import time
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from security_access import security_access
from notes_access import notes_access 

class NoteGui:
    #initilization for the app called at end of file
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

        #if valid user and pass, open the account
        if checkedReturn == "Valid":
            self.notes.withdraw()
            self.OpenNotesApp(User, pwd)
        elif checkedReturn == "Invalid":
            messagebox.showerror("Error", "Invalid Username Or Password", parent=self.notes)

    #Key for Files inside a folder
    def FolderKey(folder, password):
        keyFile = os.path.join(folder, ".key")

        #if it doesnt exist make it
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
        users = security_access.Security.load_users()

        #loop so it keeps popping up until you close it or put in a valid name
        choosingUser = True
        while choosingUser:
            newUser = simpledialog.askstring("Input", "Enter New Account Name:", parent=self.notes)
            if newUser not in users:
                break
            else:
                messagebox.showerror("Error", "Invalid Username", parent=self.notes)

        #loop so it keeps popping up until you close it or put in a valid password
        chooingPassword = True
        while chooingPassword:
            newPass = simpledialog.askstring("Input", "Enter A Password:", parent=self.notes)
            if newPass is None:
                break

            #check password is same in verify box        
            confPass = simpledialog.askstring("Input", "Confirm Password:", parent=self.notes)
            if newPass == confPass:
                canAdd = True
                break
            else:   
                messagebox.showerror("Error", "Passwords Do Not Match", parent=self.notes)
                
        if canAdd:
            security_access.Security.add_new_user(newUser,newPass)

    #UI function for checking user credentials.
    def check_user_ui(self,UserName:str,Password:str):
        checked_account, user = security_access.Security.check_user(UserName, Password)
        now = time.time()
        #check if user can attempt login
        if checked_account == "LockedOut":
            remaining = int(user["lockoutUntil"] - now)
            messagebox.showerror("Error", f"Account locked. Try again in {remaining} seconds.")
            return "LockedOut"
        elif checked_account == "Valid":
            return "Valid"
        #if the user failed to login at the max amount of times lock em out
        elif checked_account == "Blocked":
            if user["failedAttempts"] >= user.get("maxAttempts", 3):
                user["lockoutUntil"] = now + user.get("timeoutTime", 30)
                messagebox.showerror("Error",f"Too many failed attempts. Locked for {user['timeoutTime']} seconds.")
            return "Invalid"
        else:
            return "Invalid"

    #loads the login screen after logout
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

    #Opens new window upon successful login
    def OpenNotesApp(self,AcctName:str, AcctPassword:str):

        #dont touch stops an error
        afterNotesApp = None 


        current_user = {"username": AcctName, "password": AcctPassword}
        
        #create app window
        notesApp = tk.Toplevel(self.notes)
        notesApp.title("Notes")
        notesApp.geometry("1000x600")

        bigFont = font.Font(family="Helvetica", size=25)

        acctPath = os.path.join(os.getcwd(),self.accounts_path,AcctName)
        os.makedirs(acctPath, exist_ok=True)

        #what to do if you close the first app
        def onNotesAppClose():
            notesApp.destroy()
            self.notes.destroy()

        notesApp.protocol("WM_DELETE_WINDOW", onNotesAppClose)

        #default sort is aphabetical
        sort = "Alpha"


        def SetSort(by):
            nonlocal sort
            sort = by

        def CheckFiles():
            nonlocal afterNotesApp
            afterNotesApp = None

            #remove old file buttons
            for widget in scrollableFrame.winfo_children():
                widget.destroy()

            #all the notes in a dir
            note_files = notes_access.NotesAccess.list_notes(acctPath)

            #how to sort
            if sort == "Alpha":
                note_files.sort()
            elif sort == "Recent":
                note_files.sort(key=lambda f: os.path.getmtime(os.path.join(acctPath, f)), reverse=True)

            #makes each file button
            for file in note_files:
                tk.Button(
                    scrollableFrame,
                    text=file[:-4],
                    font=bigFont,
                    width=20,
                    height=2,
                    command=lambda f=file: self.OpenNote(acctPath, f, AcctPassword),
                ).pack(side=tk.TOP, pady=2)

            #used to stop an error
            #also restartes the check process every second
            afterNotesApp = notesApp.after(1000, CheckFiles)

        def CreateFile():
            #name of file
            fileName = simpledialog.askstring("Input", "Enter file name:", parent=notesApp)
            if not fileName or fileName.strip() == "":
                messagebox.showinfo("Error", "Invalid file name", parent=notesApp)
                return

            #path of file
            filepath = os.path.join(acctPath, fileName + ".txt")
            if os.path.exists(filepath):
                messagebox.showinfo("Error", "File Already Exists", parent=notesApp)
                return
            
            #does it use its own password
            useSeparate = messagebox.askyesno("File Password", "Would you like to set a separate password for this file?")

            #creates new password if use Seperate is yes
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

            #encrypted blank for a file thats empty
            encryptedBlank = security_access.Security.create_file(new_password, useSeparate, acctPath, AcctPassword, filepath)

            notes_access.NotesAccess.save_encrypted_file(filepath, encryptedBlank)
        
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
        ChangeUserSettingsButton = tk.Button(notesButtonFrame,width=25, text = "Change Settings",command=lambda: ChangeSettings(self))
        ChangeUserSettingsButton.pack(pady=2)

        sortByAlpha = tk.Button(notesButtonFrame, text="Sort A-Z", width=25, command=lambda: SetSort("Alpha"))
        sortByAlpha.pack(pady=2)
        SortByRecent = tk.Button(notesButtonFrame,width=25, text = "Sort Recent",command=lambda: SetSort("Recent"))
        SortByRecent.pack(padx=2)

        #used to change user settings
        def ChangeSettings(self):
            settings = tk.Tk()
            settings.title("Settings")
            settings.geometry("800x500")
            settingsFrame = tk.Frame(settings)
            settingsFrame.pack(pady=2)

            #find the user so settings can be changed on the json
            users = security_access.Security.load_users()
            for user in users:
                if user["username"] == AcctName:
                    user_temp = user
                    break
            
            #change time some ones locked out after reaching max attempts
            #must be atleast 5 seconds at most 600 seconds
            changeTimeoutTime = tk.Button(settingsFrame, width=35, text = "Change Failed Login Timeout Time",command=lambda: ChangeTimeoutTimer())
            changeTimeoutTime.pack(pady=2)
            def ChangeTimeoutTimer():
                newTimeout = simpledialog.askinteger("Change Timeout", "Enter new timeout time (in seconds):", parent=settings,minvalue=5, maxvalue=600)
                if newTimeout:
                    user_temp["timeoutTime"] = newTimeout
                    security_access.Security.save_users(users)
                    messagebox.showinfo("Success", f"Timeout updated to {newTimeout} seconds.", parent=settings)

            #change max amount of login attempts
            #must be atleast 1 at most 10
            changeLoginTries = tk.Button(settingsFrame, width=35, text = "Change Max Login Tries Before Lockout",command=lambda: ChangeLoginAttempts())
            changeLoginTries.pack(pady=2)
            def ChangeLoginAttempts():
                newMaxAttempts = simpledialog.askinteger("Change Max Attempts", "Enter new Max login attempts:", parent=settings,minvalue=1, maxvalue=10)
                if newMaxAttempts:
                    user_temp["maxAttempts"] = newMaxAttempts
                    security_access.Security.save_users(users)
                    messagebox.showinfo("Success", f"Max Attempts updated to {newMaxAttempts}.", parent=settings)

            #changeUserName
            changeUserName = tk.Button(settingsFrame, width=35, text = "Change Username",command=lambda: change_username_ui())
            changeUserName.pack(pady=2)
            def change_username_ui():
                new_username = simpledialog.askstring("Change UserName", "Enter new Username:", parent=settings)
                #if blank or already taken throw invalid
                if not new_username:
                    messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                    return
                if new_username:
                    if any(u["username"] == new_username for u in users):
                        messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                        return
                    #else actually change it
                    nonlocal acctPath
                    acctPath = security_access.Security.change_username(new_username, user_temp, current_user, self.accounts_path, users)
                    messagebox.showinfo("Success", f"Username changed to {new_username}.", parent=settings)
                    
            #change password
            changePassword = tk.Button(settingsFrame, width=35, text = "Change Password",command=lambda: change_password_ui())
            changePassword.pack(pady=2)
            def change_password_ui():
                new_password = simpledialog.askstring("Change Password", "Enter new Password:", parent=settings,show="*")
                if not new_password:
                    messagebox.showinfo("Error", "Password is Invalid.", parent=settings)
                    return
                confirmPassword = simpledialog.askstring("Confirm Password", "Confirm Password:", parent=settings,show="*")
                if new_password != confirmPassword:
                    messagebox.showerror("Error", "Passwords do not match.", parent=settings)
                    return
                security_access.Security.change_password(new_password, users, user_temp)
                messagebox.showinfo("Success", "Password updated successfully.", parent=settings)

            #exit settings menu button same as closing window
            exitButton = tk.Button(settingsFrame, width=25, text = "EXIT",command=lambda: settings.destroy())
            exitButton.pack(pady=2)

        #logs user out
        exitToLogin = tk.Button(notesButtonFrame,width=25, text = "Logout",command=lambda: ExitToLogin())
        exitToLogin.pack(pady=2)
        def ExitToLogin(self):
            nonlocal afterNotesApp
            if afterNotesApp:
                notesApp.after_cancel(afterNotesApp)
                afterNotesApp = None
            notesApp.destroy()
            
            self.notes.deiconify()

        #ui stuff for looks
        separatorLine = tk.Frame(notesApp, height=2, bd=1, relief="sunken")
        separatorLine.pack(fill="x", padx=5, pady=5)

        #ui stuff for the notes frame
        notesFrame = tk.Frame(notesApp)
        notesFrame.pack(fill="both", expand=True)

        canvas = tk.Canvas(notesFrame)
        scrollbar = tk.Scrollbar(notesFrame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        #allows notes to be scrollable
        scrollableFrame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=scrollableFrame, anchor="nw")

        def OnFrameConfigure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        scrollableFrame.bind("<Configure>", OnFrameConfigure)

        canvas.bind("<Enter>", BindMousewheel)
        canvas.bind("<Leave>", UnbindMousewheel)

        CheckFiles()

    #Used to open an actual note
    def OpenNote(self,account_path,fileName,account_password):
        #finds the path of the file by hte name of it
        path = os.path.join(account_path, fileName)
        file_key_path = path + ".filekey"
        cipher = None

        file_password = None
        if os.path.exists(file_key_path):
            salt = open(file_key_path, "rb").read()
            file_password = simpledialog.askstring("Input", "Enter file password:", show="*")
            
        cipher = security_access.Security.load_file_encryption(file_key_path, account_path, account_password, file_password)
        
        #needed for a potential error handling dont touch
        saveAfter = None

        #saves files data
        def SaveEncryptedFile(data):
            encrypted = security_access.Security.save_encrypted_file(data, cipher)
            notes_access.NotesAccess.save_encrypted_file(path, encrypted)

        #load file if it has a password
        def LoadEncryptedFile():
            encrypted = notes_access.NotesAccess.load_encrypted_file(path)
            if not encrypted:
                return None
            try:
                decrypted = security_access.Security.load_encrypted_file(encrypted, cipher)
                return decrypted
            except Exception:
                messagebox.showerror("Error", "Incorrect file password")
                return None

        #deletes a file and closes the window for it
        def DeleteFile():
            notes_access.NotesAccess.delete_note_file(path)
            note.destroy()

        #used if file is password protected
        content = LoadEncryptedFile()
        if content is None:
            messagebox.showerror("Error", "Incorrect file password")
            return

        #note ui stuff
        note = tk.Toplevel()
        note.title(fileName[:-4])
        note.geometry("1000x600")

        notesFrame = tk.Frame(note)
        notesFrame.pack()

        textbox = tk.Text(note, wrap="word")
        textbox.pack(fill="both", expand=True)
        textbox.insert("1.0", content)

        #button for deleting file
        tk.Button(notesFrame, text="Delete File", command=DeleteFile).pack(pady=2)

        #save feature automatically done
        def save():
            nonlocal saveAfter
            SaveEncryptedFile(textbox.get("1.0", tk.END))
            saveAfter = note.after(1000, save)

        #what to do when the windows closed
        def OnClose():
            nonlocal saveAfter
            if saveAfter:
                note.after_cancel(saveAfter)
                saveAfter = None
            note.destroy()

        note.protocol("WM_DELETE_WINDOW", OnClose)
        save()


app = NoteGui()
