import tkinter as tk
from tkinter import simpledialog
import os as os
import shutil as shutil

folder_name = "NoteFiles"

os.makedirs(folder_name, exist_ok=True)
    

folder_path = os.path.join(os.getcwd(), folder_name)

#Opens main window Sets window title and size
notes = tk.Tk()
notes.title("Encrypted Notes Login")
notes.geometry("1000x600")

# Temporary user and password list
users = ["MN4M","1"]
passes = ["admin","1"]

#current login check system needs to be repalced
def loginCheck():
    user = UserName.get()
    password = Passwordbox.get()
    
    if user in users:
        index = users.index(user)
        if password == passes[index]:
            openNotesApp()
            notes.destroy()  # closes the app
        else:
            print("Incorrect password.")
    else:
        print("Username not found.")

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

#Opens new window upon successful login
def openNotesApp():
    notesApp = tk.Tk()
    notesApp.title("Notes")
    notesApp.geometry("1000x600")

    ##new notes button
    notesButtonFrame = tk.Frame(notesApp)
    notesButtonFrame.pack(pady=5)

    creatNoteButton = tk.Button(notesButtonFrame, text = "Create File",command=lambda: createFile())
    creatNoteButton.pack(pady=2)

    ##open note

    notesFrame = tk.Frame(notesApp)
    notesFrame.pack(fill="both", expand=True)

    canvas = tk.Canvas(notesFrame)
    scrollbar = tk.Scrollbar(notesFrame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    scrollable_frame = tk.Frame(canvas)
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

    def on_scroll(event):
        if scrollable_frame.winfo_reqheight() > canvas.winfo_height():
            if event.num == 4 or event.delta > 0:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5 or event.delta < 0:
                canvas.yview_scroll(1, "units")
    
    def on_frame_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def _bind_mousewheel(event):
        canvas.bind_all("<MouseWheel>", on_scroll)

    def _unbind_mousewheel(event):
        canvas.unbind_all("<MouseWheel>")

    scrollable_frame.bind("<Configure>", on_frame_configure)
    canvas.bind("<Enter>", _bind_mousewheel)
    canvas.bind("<Leave>", _unbind_mousewheel)

    def CheckFiles():
        for widget in scrollable_frame.winfo_children():
            widget.destroy()

        for file in os.listdir(folder_path):
            fileName = file[:-4]
            tk.Button(scrollable_frame, text=fileName,command=lambda f=file: openFile(f)).pack(pady=2)

        notesApp.after(1000, CheckFiles)

    def createFile():
        fileName = simpledialog.askstring("Input", "Enter your File name:")
        fileName = fileName + ".txt"
        filePath = os.path.join(folder_path, fileName)
        open(filePath, "w").close()


        openNote(fileName)

    def openFile(fileName):
        openNote(fileName)
    notesApp.after(1000, CheckFiles)

def openNote(fileName):

    path = os.path.join(folder_path, fileName)

    note = tk.Tk()
    note.title(fileName[:-4])
    note.geometry("1000x600")

    notesFrame = tk.Frame(note)
    notesFrame.pack()


    with open(path, "r", encoding="utf-8") as file:
        content = file.read()

    textbox = tk.Text(note, wrap="word")
    textbox.pack(fill="both", expand=True)
    textbox.insert("1.0", content)

    def save():
        with open(path, "w", encoding="utf-8") as f:
            f.write(textbox.get("1.0", tk.END))

    tk.Button(notesFrame, text = "Save",command= save).pack(pady=2)
    
    def deleteFile():
        os.remove(path)
        note.destroy()
    
    tk.Button(notesFrame, text = "Delete File",command= lambda : deleteFile()).pack(pady=2)

# Start the program

notes.mainloop()
