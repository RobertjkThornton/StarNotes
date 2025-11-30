#Created by Robby Thornton(J00717042), Reeshi Ghosal (J00687363), William Starling (J00709906), Jack Mason (J00706241) 

import tkinter as tk
from tkinter import simpledialog, messagebox, font
import os
import sys
import base64
import time
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
import security_access
import notes_access 

def sanitize_path_component(name):
    """Sanitize filename or username to prevent path traversal attacks.
    Removes path separators and parent directory references while allowing
    all other characters (including special chars for passwords)."""
    if not name:
        return None
    
    # Remove any path separators and parent directory references
    # This prevents traversal attacks like "../../file" or "..\\file"
    sanitized = name.replace("..", "").replace("/", "").replace("\\", "").replace(":", "")
    
    # Remove any null bytes that could truncate filenames
    sanitized = sanitized.replace("\x00", "")
    
    # Strip leading/trailing whitespace and dots (which can cause issues on some filesystems)
    sanitized = sanitized.strip().strip(".")
    
    return sanitized if sanitized else None

class NoteGui:
    #initilization for the app called at end of file
    def __init__(self):
        try:
            os.makedirs("Accounts", exist_ok=True)
            self.accounts_path = os.path.join(os.getcwd(), "Accounts")
            
            # Test that user database is accessible before starting UI
            security_access.Security.load_users()

            # Main window
            self.notes = tk.Tk()
            self.notes.title("Encrypted Notes Login")
            self.notes.geometry("1000x600")

            self.user_name = None
            self.password_box = None

            self.load_login()

            self.notes.mainloop()
        except RuntimeError as e:
            # Critical error loading user database - alert user and exit safely
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Critical Error",
                f"Cannot start application:\n\n{str(e)}\n\nThe application will now exit. Please check your files or restore from backup."
            )
            root.destroy()
            sys.exit(1)
    

    # --------------------------------------------------------
    # LOGIN + ACCOUNT MANAGEMENT
    # --------------------------------------------------------

    #checks users login information
    def login_check(self):
        user = self.user_name.get()
        pwd = self.password_box.get()  # store password before destroying window
        checked_return = self.check_user_ui(user, pwd)

        self.user_name.delete(0, tk.END)
        self.password_box.delete(0, tk.END)   

        #if valid user and pass, open the account
        if checked_return == "Valid":
            self.notes.withdraw()
            self.open_notes_app(user, pwd)
        elif checked_return == "Invalid":
            messagebox.showerror("Error", "Invalid Username Or Password", parent=self.notes)

    #UI for creating a new account.
    def create_acct(self):
        new_user:simpledialog
        new_pass:simpledialog
        can_add = False
        try:
            users = security_access.Security.load_users()
        except RuntimeError as e:
            result = messagebox.askyesno(
                "Critical Database Error",
                f"Cannot access user database:\n\n{str(e)}\n\nThis is a critical error. Do you want to exit the application now?\n\n(Continuing may risk data loss)",
                parent=self.notes
            )
            if result:  # User clicked Yes
                self.notes.destroy()
                sys.exit(1)
            return

        #loop so it keeps popping up until you close it or put in a valid name
        choosing_user = True
        while choosing_user:
            new_user = simpledialog.askstring("Input", "Enter New Account Name:", parent=self.notes)
            if new_user is None:  # User cancelled
                return
            new_user = sanitize_path_component(new_user)
            if not new_user:
                messagebox.showerror("Error", "Invalid Username (cannot contain path separators)", parent=self.notes)
                continue
            if new_user not in users:
                break
            else:
                messagebox.showerror("Error", "Invalid Username", parent=self.notes)

        #loop so it keeps popping up until you close it or put in a valid password
        chooing_password = True
        while chooing_password:
            new_pass = simpledialog.askstring("Input", "Enter A Password:", parent=self.notes)
            if new_pass is None:
                break

            #check password is same in verify box        
            conf_pass = simpledialog.askstring("Input", "Confirm Password:", parent=self.notes)
            if new_pass == conf_pass:
                can_add = True
                break
            else:   
                messagebox.showerror("Error", "Passwords Do Not Match", parent=self.notes)
                
        if can_add:
            hashed = security_access.Security.hash_username(new_user)
            success = security_access.Security.add_new_user(hashed, new_pass)
            if success == "UserAdded":
                messagebox.showinfo("Success", "Account Created Successfully", parent=self.notes)
            elif success == "UserExists":
                messagebox.showerror("Error", "Username already exists.", parent=self.notes)
            

    #UI function for checking user credentials.
    def check_user_ui(self, user_name:str, password:str):
        try:
            checked_account, user = security_access.Security.check_user(user_name, password)
        except RuntimeError as e:
            result = messagebox.askyesno(
                "Critical Database Error",
                f"Cannot access user database:\n\n{str(e)}\n\nThis is a critical error. Do you want to exit the application now?\n\n(Continuing may risk data loss)",
                parent=self.notes
            )
            if result:  # User clicked Yes
                self.notes.destroy()
                sys.exit(1)
            return "Invalid"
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
    def load_login(self):
        login_name_frame = tk.Frame(self.notes)
        login_name_frame.pack(pady=20)

        tk.Label(login_name_frame, text="Username", width=15).pack(side=tk.LEFT, padx=5)
        self.user_name = tk.Entry(login_name_frame, width=30)
        self.user_name.pack(side=tk.LEFT, padx=5)

        login_pass_frame = tk.Frame(self.notes)
        login_pass_frame.pack(pady=10)

        tk.Label(login_pass_frame, text="Password", width=15).pack(side=tk.LEFT, padx=5)
        self.password_box = tk.Entry(login_pass_frame, width=30, show="*")
        self.password_box.pack(side=tk.LEFT, padx=5)

        tk.Button(self.notes, text="Login", width=15, command=self.login_check).pack(pady=20)
        tk.Button(self.notes, text="Create New Account", width=15, command=self.create_acct).pack(pady=20)

    #Opens new window upon successful login
    def open_notes_app(self, acct_name:str, acct_password:str):

        #dont touch stops an error
        after_notes_app = None 


        current_user = {"username": acct_name, "password": acct_password}
        
        #create app window
        notes_app = tk.Toplevel(self.notes)
        notes_app.title("Notes")
        notes_app.geometry("1000x600")

        big_font = font.Font(family="Helvetica", size=25)

        hashed = security_access.Security.hash_username(current_user["username"])
        acct_path = os.path.join(self.accounts_path, hashed)
        
        os.makedirs(acct_path, exist_ok=True)

        #what to do if you close the first app
        def on_notes_app_close():
            notes_app.destroy()
            self.notes.destroy()

        notes_app.protocol("WM_DELETE_WINDOW", on_notes_app_close)

        #default sort is aphabetical
        sort = "Alpha"


        def set_sort(by):
            nonlocal sort
            sort = by

        def check_files():
            nonlocal after_notes_app
            after_notes_app = None

            #remove old file buttons
            for widget in scrollable_frame.winfo_children():
                widget.destroy()

            #all the notes in a dir
            note_files = notes_access.NotesAccess.list_notes(acct_path)

            #how to sort
            if sort == "Alpha":
                note_files.sort()
            elif sort == "Recent":
                note_files.sort(key=lambda f: os.path.getmtime(os.path.join(acct_path, f)), reverse=True)

            #makes each file button
            for file in note_files:
                tk.Button(
                    scrollable_frame,
                    text=file[:-4],
                    font=big_font,
                    width=20,
                    height=2,
                    command=lambda f=file: self.open_note(acct_path, f, current_user["password"]),
                ).pack(side=tk.TOP, pady=2)

            #used to stop an error
            #also restartes the check process every second
            after_notes_app = notes_app.after(1000, check_files)

        def create_file():
            #name of file
            file_name = simpledialog.askstring("Input", "Enter file name:", parent=notes_app)
            if not file_name or file_name.strip() == "":
                messagebox.showinfo("Error", "Invalid file name", parent=notes_app)
                return
            
            # Sanitize filename to prevent path traversal
            file_name = sanitize_path_component(file_name)
            if not file_name:
                messagebox.showinfo("Error", "Invalid file name (cannot contain path separators)", parent=notes_app)
                return

            #path of file
            filepath = os.path.join(acct_path, file_name + ".txt")
            if os.path.exists(filepath):
                messagebox.showinfo("Error", "File Already Exists", parent=notes_app)
                return
            
            #does it use its own password
            use_separate = messagebox.askyesno("File Password", "Would you like to set a separate password for this file?")

            #creates new password if use Seperate is yes
            new_password = ""
            if use_separate:
                new_password = simpledialog.askstring("Input", "Enter a file password:", show="*")
                if new_password is None or new_password.strip() == "":
                    messagebox.showinfo("Error", "File password cannot be blank.", parent=notes_app)
                    return
                conf = simpledialog.askstring("Input", "Confirm file password:", show="*")
                if new_password != conf:
                    messagebox.showinfo("Error", "Passwords do not match.", parent=notes_app)
                    return

            #encrypted blank for a file thats empty
            encrypted_blank = security_access.Security.create_file(new_password, use_separate, acct_path, current_user["password"], filepath)

            notes_access.NotesAccess.save_encrypted_file(filepath, encrypted_blank)
        
        #scroll control
        def on_scroll(event):
            if scrollable_frame.winfo_reqheight() > canvas.winfo_height(): #only scrolls if the amount is bigger than window height
                if event.num == 4 or event.delta > 0:
                    canvas.yview_scroll(-1, "units")
                elif event.num == 5 or event.delta < 0:
                    canvas.yview_scroll(1, "units")
        
        #the clickable scroll bar
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        #sets mouse wheel to scroll if on within anywhere on the window
        def bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", on_scroll)

        #undoes the mouse bind
        def unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        

        ##new notes button
        notes_button_frame = tk.Frame(notes_app)
        notes_button_frame.pack(pady=5)
        tk.Button(notes_button_frame, text="Create File", width=25, command=create_file).pack(pady=2)
        
        ##change settings button
        change_user_settings_button = tk.Button(notes_button_frame,width=25, text = "Change Settings",command=lambda: change_settings(self))
        change_user_settings_button.pack(pady=2)

        sort_by_alpha = tk.Button(notes_button_frame, text="Sort A-Z", width=25, command=lambda: set_sort("Alpha"))
        sort_by_alpha.pack(pady=2)
        sort_by_recent = tk.Button(notes_button_frame,width=25, text = "Sort Recent",command=lambda: set_sort("Recent"))
        sort_by_recent.pack(padx=2)

        #used to change user settings
        def change_settings(self):
            settings = tk.Tk()
            settings.title("Settings")
            settings.geometry("800x500")
            settings_frame = tk.Frame(settings)
            settings_frame.pack(pady=2)

            #find the user so settings can be changed on the json
            try:
                users = security_access.Security.load_users()
            except RuntimeError as e:
                result = messagebox.askyesno(
                    "Critical Database Error",
                    f"Cannot access user database:\n\n{str(e)}\n\nThis is a critical error. Do you want to exit the application now?\n\n(Continuing may risk data loss)",
                    parent=settings
                )
                settings.destroy()
                if result:  # User clicked Yes
                    notes_app.destroy()
                    self.notes.destroy()
                    sys.exit(1)
                return
            user_temp = None
            for user in users:
                hashed_acct = security_access.Security.hash_username(current_user["username"])
                if user["username"] == hashed_acct:
                    user_temp = user
                    break
            
            #change time some ones locked out after reaching max attempts
            #must be atleast 5 seconds at most 600 seconds
            change_timeout_time = tk.Button(settings_frame, width=35, text = "Change Failed Login Timeout Time",command=lambda: change_timeout_timer())
            change_timeout_time.pack(pady=2)
            def change_timeout_timer():
                new_timeout = simpledialog.askinteger("Change Timeout", "Enter new timeout time (in seconds):", parent=settings,minvalue=5, maxvalue=600)
                if new_timeout:
                    user_temp["timeoutTime"] = new_timeout
                    security_access.Security.save_users(users)
                    messagebox.showinfo("Success", f"Timeout updated to {new_timeout} seconds.", parent=settings)

            #change max amount of login attempts
            #must be atleast 1 at most 10
            change_login_tries = tk.Button(settings_frame, width=35, text = "Change Max Login Tries Before Lockout",command=lambda: change_login_attempts())
            change_login_tries.pack(pady=2)
            def change_login_attempts():
                new_max_attempts = simpledialog.askinteger("Change Max Attempts", "Enter new Max login attempts:", parent=settings,minvalue=1, maxvalue=10)
                if new_max_attempts:
                    user_temp["maxAttempts"] = new_max_attempts
                    security_access.Security.save_users(users)
                    messagebox.showinfo("Success", f"Max Attempts updated to {new_max_attempts}.", parent=settings)

            #changeUserName
            change_user_name = tk.Button(settings_frame, width=35, text = "Change Username",command=lambda: change_username_ui())
            change_user_name.pack(pady=2)
            def change_username_ui():
                new_username = simpledialog.askstring("Change UserName", "Enter new Username:", parent=settings)
                #if blank or already taken throw invalid
                if not new_username:
                    messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                    return
                
                # Sanitize username to prevent path traversal
                new_username = sanitize_path_component(new_username)
                if not new_username:
                    messagebox.showerror("Error", "Username is Invalid (cannot contain path separators).", parent=settings)
                    return
                
                if new_username:
                    if any(u["username"] == new_username for u in users):
                        messagebox.showerror("Error", "Username is Invalid.", parent=settings)
                        return
                    #else actually change it
                    nonlocal acct_path
                    nonlocal current_user
                    nonlocal user_temp
                    acct_path, current_user, user_temp = security_access.Security.change_username(new_username, current_user, user_temp, self.accounts_path, users)
                    messagebox.showinfo("Success", f"Username changed to {new_username}.", parent=settings)
                    
            #change password
            change_password = tk.Button(settings_frame, width=35, text = "Change Password",command=lambda: change_password_ui())
            change_password.pack(pady=2)
            def change_password_ui():
                old_password = simpledialog.askstring("Current Password", "Enter current Password:", parent=settings, show="*")
                if old_password is None or old_password == "":
                    messagebox.showinfo("Error", "Current password is required.", parent=settings)
                    return

                new_password = simpledialog.askstring("Change Password", "Enter new Password:", parent=settings, show="*")
                if new_password is None or new_password == "":
                    messagebox.showinfo("Error", "Password is Invalid.", parent=settings)
                    return
                confirm_password = simpledialog.askstring("Confirm Password", "Confirm Password:", parent=settings, show="*")
                if new_password != confirm_password:
                    messagebox.showerror("Error", "Passwords do not match.", parent=settings)
                    return

                # pass old password into change_password and check result
                success = security_access.Security.change_password(old_password, new_password, users, user_temp, current_user["username"], acct_path)
                if success:
                    current_user["password"] = new_password
                    messagebox.showinfo("Success", "Password updated successfully.", parent=settings)
                else:
                    messagebox.showerror("Error", "Old password is incorrect.", parent=settings)

            #exit settings menu button same as closing window
            exit_button = tk.Button(settings_frame, width=25, text = "EXIT",command=lambda: settings.destroy())
            exit_button.pack(pady=2)

        #logs user out
        exit_to_login = tk.Button(notes_button_frame,width=25, text = "Logout",command=lambda: Exit_to_login(self))
        exit_to_login.pack(pady=2)
        def Exit_to_login(self):
            nonlocal after_notes_app
            if after_notes_app:
                notes_app.after_cancel(after_notes_app)
                after_notes_app = None
            notes_app.destroy()
            
            self.notes.deiconify()

        #ui stuff for looks
        separator_line = tk.Frame(notes_app, height=2, bd=1, relief="sunken")
        separator_line.pack(fill="x", padx=5, pady=5)

        #ui stuff for the notes frame
        notes_frame = tk.Frame(notes_app)
        notes_frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(notes_frame)
        scrollbar = tk.Scrollbar(notes_frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        #allows notes to be scrollable
        scrollable_frame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        scrollable_frame.bind("<Configure>", on_frame_configure)

        canvas.bind("<Enter>", bind_mousewheel)
        canvas.bind("<Leave>", unbind_mousewheel)

        check_files()

    #Used to open an actual note
    def open_note(self,account_path,fileName,account_password):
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
        save_after = None

        #saves files data
        def save_encrypted_file(data):
            encrypted = security_access.Security.save_encrypted_file(data, cipher)
            notes_access.NotesAccess.save_encrypted_file(path, encrypted)

        #load file if it has a password
        def load_encrypted_file():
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
        def delete_file():
            notes_access.NotesAccess.delete_note_file(path)
            note.destroy()

        #used if file is password protected
        content = load_encrypted_file()
        if content is None:
            messagebox.showerror("Error", "Incorrect file password")
            return

        #note ui stuff
        note = tk.Toplevel()
        note.title(fileName[:-4])
        note.geometry("1000x600")

        notes_frame = tk.Frame(note)
        notes_frame.pack()

        textbox = tk.Text(note, wrap="word")
        textbox.pack(fill="both", expand=True)
        textbox.insert("1.0", content)

        #button for deleting file
        tk.Button(notes_frame, text="Delete File", command=delete_file).pack(pady=2)

        #save feature automatically done
        def save():
            nonlocal save_after
            save_encrypted_file(textbox.get("1.0", tk.END))
            save_after = note.after(1000, save)

        #what to do when the windows closed
        def on_close():
            nonlocal save_after
            if save_after:
                note.after_cancel(save_after)
                save_after = None
            note.destroy()

        note.protocol("WM_DELETE_WINDOW", on_close)
        save()


app = NoteGui()
