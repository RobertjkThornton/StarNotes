import tkinter as tk

from tkinter import simpledialog
from tkinter import messagebox
from tkinter import font
import bcrypt
import os
import json


os.makedirs("Accounts", exist_ok=True)
accountsPath = os.path.join(os.getcwd(), "Accounts")

#Opens main window Sets window title and size
notes = tk.Tk()
notes.title("Encrypted Notes Login")
notes.geometry("1000x600")


#login check
def loginCheck():
    User = UserName.get()
    if CheckUser(User,Passwordbox.get()):
        openNotesApp(User)
        notes.destroy()  # closes the app
    else:
        messagebox.showerror("Error", "Invalid Username Or Password", parent=notes)

def createAcct():
    newUser:str
    newPass:str
    canAdd = False
    users = load_users()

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
        addNewUser(newUser,newPass)

def addNewUser(UserName:str,Password:str):
    passBytes = Password.encode("utf-8")
    hashed = bcrypt.hashpw(passBytes, bcrypt.gensalt())
    record = {"username":UserName, "hash":hashed.decode("utf-8")}
    with open("Users.txt", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

def load_users():
    users = {}
    if os.path.exists("Users.txt"):
        with open("Users.txt", "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                users[rec["username"]] = rec["hash"].encode("utf-8")
    return users

def CheckUser(UserName:str,Password:str):
    users = load_users()
    if UserName not in users:
        return False
    stored_hash = users[UserName]  # bytes
    return bcrypt.checkpw(Password.encode("utf-8"), stored_hash)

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
loginButton = tk.Button(notes, text="Login", width=15, command=loginCheck)
loginButton.pack(pady=20)

#### Create Account
createAccount = tk.Button(notes, text="Create New Account", width=15, command=createAcct)
createAccount.pack(pady=20)

#Opens new window upon successful login
def openNotesApp(AcctName:str):
    #create app window
    notesApp = tk.Tk()
    notesApp.title("Notes")
    notesApp.geometry("1000x600")

    bigFont = font.Font(family="Helvetica", size=50)

    acctPath = os.path.join(os.getcwd(),accountsPath,AcctName)
    os.makedirs(acctPath, exist_ok=True)

    #creates new file buttons to open and updates for new/deleted ones
    def CheckFiles():
        

        #removes all avalible buttons for files
        for widget in scrollable_frame.winfo_children():
            widget.destroy()

        #creates new ones for every file with the apropriate name
        for file in os.listdir(acctPath):
            fileName = file[:-4]
            tk.Button(scrollable_frame, text=fileName,font=bigFont,width=20, height=2,command=lambda f=file: openNote(acctPath,f)).pack(side=tk.TOP,pady=2)

        #restarts the checkfiles update after a second
        notesApp.after(1000, CheckFiles)

    #function to create a new file
    def createFile():
        #popup to get name
        fileName = simpledialog.askstring("Input", "Enter your File name:")
        #check names not just spaces or empty
        if fileName is None or fileName.isspace() or fileName == "":
            messagebox.showinfo("Error", "Name Must Not Be Blank",parent=notesApp)
            createFile()
            return
        
        #adds .txt as a requirment
        fileName = fileName + ".txt"

        filePath = os.path.join(acctPath, fileName)

        #deosnt allow the creation of file of same name so it wont overwrite a file
        if os.path.exists(filePath):
            messagebox.showinfo("Error", "File Already Exists",parent=notesApp)
            createFile()
        else:
            open(filePath, "w").close()
            openNote(acctPath,fileName)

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
    def _bind_mousewheel(event):
        canvas.bind_all("<MouseWheel>", on_scroll)

    #undoes the mouse bind
    def _unbind_mousewheel(event):
        canvas.unbind_all("<MouseWheel>")
    

    ##new notes button
    notesButtonFrame = tk.Frame(notesApp)
    notesButtonFrame.pack(pady=5)

    creatNoteButton = tk.Button(notesButtonFrame, text = "Create File",command=lambda: createFile())
    creatNoteButton.pack(pady=2)
    
    #Notes Display
    notesFrame = tk.Frame(notesApp)
    notesFrame.pack(fill="both", expand=True)

    #scroll gui
    canvas = tk.Canvas(notesFrame)
    scrollbar = tk.Scrollbar(notesFrame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    scrollable_frame = tk.Frame(canvas)
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

    scrollable_frame.bind("<Configure>", on_frame_configure)
    canvas.bind("<Enter>", _bind_mousewheel)
    canvas.bind("<Leave>", _unbind_mousewheel)


    #inital run of CheckFiles
    CheckFiles()

def openNote(acctPath,fileName):
    
    ##needed for a potential error handling
    saveAfter = None

    #autosave of the file
    def save():
        nonlocal saveAfter
        with open(path, "w", encoding="utf-8") as f:
            f.write(textbox.get("1.0", tk.END))
        #times it to save again after 1 second
        saveAfter = note.after(1000, save)

    #avoids an error with the autosave by cancelling the autosave task
    def onClose():
        nonlocal saveAfter
        if saveAfter:
            note.after_cancel(saveAfter)
            saveAfter = None
        note.destroy()

    #delete file
    def deleteFile():
        nonlocal saveAfter
        if saveAfter:
            note.after_cancel(saveAfter)
            saveAfter = None
        os.remove(path)
        note.destroy()
        
    #finds the path of the file by hte name of it
    path = os.path.join(acctPath, fileName)

    #create note window
    note = tk.Tk()
    note.title(fileName[:-4])
    note.geometry("1000x600")

    notesFrame = tk.Frame(note)
    notesFrame.pack()

    #opens file
    with open(path, "r", encoding="utf-8") as file:
        content = file.read()

    #text box for all the notes stuff
    textbox = tk.Text(note, wrap="word")
    textbox.pack(fill="both", expand=True)
    textbox.insert("1.0", content)
    
    #delete file button
    tk.Button(notesFrame, text = "Delete File",command= lambda : deleteFile()).pack(pady=2)
    note.protocol("WM_DELETE_WINDOW", onClose)
    save()
    
# Start the program

notes.mainloop()
