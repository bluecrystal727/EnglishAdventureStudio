import ctypes
import os
from pathlib import Path
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import winsound
import publisher
from publisher import export_name, database, load, save, new_book, new_lesson, lines, render, pack, OUT, AUDIENCES, THEMES, LEVELS, VOICES

NAVY, TEAL, INK, MUTE, PAGE = "#153347", "#006d6b", "#142f44", "#466277", "#f0f4f7"

class Studio:
    def __init__(self, root, db=None):
        self.root = root
        root.title("English Adventure Studio   /   Textbook editor")
        root.geometry(f"{min(1180,root.winfo_screenwidth()-50)}x{min(790,root.winfo_screenheight()-100)}")
        root.minsize(890,580)
        root.configure(bg=PAGE)
        root.option_add("*Font", "{Segoe UI} 10")
        self.db = database() if db is None else db
        self.books = load(self.db) or [new_book()]
        self.book = self.lesson = None
        self.busy = False
        self.events = queue.Queue()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-s>", lambda e: self.commit() if not self.busy else None)
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TEntry", padding=7, fieldbackground="white", bordercolor="#cddae2")
        s.configure("TCombobox", padding=6, arrowsize=16)
        s.map("TCombobox", fieldbackground=[("readonly", "white")], foreground=[("readonly", INK)])
        s.configure("TCheckbutton", background=PAGE, foreground=INK)
        rail = tk.Frame(root,bg=NAVY,width=242)
        rail.pack(side="left",fill="y")
        rail.pack_propagate(False)
        self.label(rail,"  ENGLISH ADVENTURE",12,"#86e1cf",True).pack(anchor="w",padx=12,pady=(23,0))
        self.label(rail,"Studio",24,"white",True).pack(anchor="w",padx=19,pady=(0,20))
        self.booklist = self.listing(rail,"TEXTBOOKS", self.pick_book, 5)
        self.button(rail,"+  New textbook",self.add_book,"#284e64").pack(fill="x",padx=13,pady=10)
        self.lessonlist = self.listing(rail,"LESSONS",self.pick_lesson,6,True)
        self.button(rail,"+  Add lesson",self.add_lesson,"#284e64").pack(fill="x",padx=13,pady=12)
        main = tk.Frame(root,bg=PAGE)
        main.pack(fill="both",expand=True,padx=26,pady=16)
        top = self.row(main)
        self.label(top,"Textbook editor",18,INK,True).pack(side="left")
        self.button(top,"Publish .dat",self.publish).pack(side="right")
        self.button(top,"Save draft",self.commit,"#dce8ef",INK).pack(side="right",padx=8)
        self.fields = {}
        self.field(main,"title","Book title")
        row = self.row(main)
        for k,label,items in [("audience","Audience",AUDIENCES),("level","Proficiency",LEVELS),("theme","Visual theme",THEMES)]:
            self.field(row,k,label,items,True)
        row = self.row(main)
        self.role, self.dictation = tk.BooleanVar(), tk.BooleanVar()
        for name,v in [("Role play",self.role),("Dictation",self.dictation)]:
            ttk.Checkbutton(row,text=name,variable=v).pack(side="left",pady=8,padx=(0,16))
        self.version = self.label(row,"",10,TEAL,True)
        self.version.pack(side="right")
        row = self.row(main)
        self.field(row,"unit","Unit",horizontal=True)
        self.field(row,"lesson","Lesson title",horizontal=True)
        self.field(row,"first","First voice",VOICES,True)
        self.field(row,"other","Other voices",VOICES,True)
        row = self.row(main)
        self.label(row,"Dialogue",13,INK,True).pack(side="left",pady=(12,3))
        for text,fn in [("Remove lesson",self.remove),("Move down",lambda:self.move(1)),("Move up",lambda:self.move(-1))]:
            tk.Button(row,text=text,command=fn,fg=MUTE,bg=PAGE,bd=0,cursor="hand2").pack(side="right",padx=4)
        self.label(main,"One turn per line. Use Speaker: Sentence | Optional translation or hint",10,MUTE).pack(anchor="w")
        container = tk.Frame(main,bg="white",highlightthickness=1,highlightbackground="#cddae2")
        container.pack(fill="both",expand=True,pady=8)
        scroll = ttk.Scrollbar(container)
        scroll.pack(side="right",fill="y")
        self.script = tk.Text(container,font=("Segoe UI",12),height=4,padx=14,pady=9,wrap="word",spacing3=7,
                              fg=INK,bd=0,undo=True,yscrollcommand=scroll.set)
        scroll.config(command=self.script.yview)
        self.script.pack(fill="both",expand=True)
        row = self.row(main)
        self.button(row,"Play current line",self.preview,"#dce8ef",INK).pack(side="left")
        self.button(row,"Open exports",self.exports,"#dce8ef",INK).pack(side="right")
        self.status = self.label(main,"",10,TEAL,True)
        self.status.pack(fill="x",pady=(8,0))
        self.show(0,0)
        self.status.config(text="Drafts stay on this PC. Share only published .dat files.")
        root.after(120,self.poll)

    def label(self,p,text,size=10,fg=INK,bold=False):
        return tk.Label(p,text=text,bg=p["bg"],fg=fg,anchor="w",font=("Segoe UI",size,"bold" if bold else "normal"))
    def row(self,parent):
        row = tk.Frame(parent,bg=PAGE)
        row.pack(fill="x")
        return row
    def button(self,p,title,fn,bg=TEAL,fg="white"):
        return tk.Button(p,text=title,command=fn,fg=fg,bg=bg,activebackground="#b5dfde",
                         font=("Segoe UI",10,"bold"),cursor="hand2",bd=0,padx=13,pady=8)
    def listing(self,p,label,fn,height,expand=False):
        self.label(p,label,9,"#b2c7d4",True).pack(anchor="w",padx=18,pady=(10,6))
        box = tk.Listbox(p,exportselection=False,relief="flat",bd=0,highlightthickness=0,
                         activestyle="none",height=height,fg="white",bg=NAVY,
                         selectbackground=TEAL,selectforeground="white",font=("Segoe UI",11))
        box.pack(fill="both",expand=expand,padx=10)
        box.bind("<<ListboxSelect>>",fn)
        return box
    def field(self,p,key,label,options=None,horizontal=False):
        f = tk.Frame(p,bg=PAGE)
        f.pack(side="left" if horizontal else "top",fill="x",expand=horizontal,padx=(0,8) if horizontal else 0)
        self.label(f,label,10,MUTE,True).pack(anchor="w",pady=(7,3))
        v = self.fields[key] = tk.StringVar()
        widget = ttk.Combobox(f,textvariable=v,values=options,state="readonly",width=11) if options else ttk.Entry(f,textvariable=v,width=19)
        widget.pack(fill="x")
    def show(self,b,l):
        self.b, self.l = b,l
        self.book = self.books[b]
        self.lesson = self.book["lessons"][l]
        for key,v in self.fields.items():
            v.set(self.lesson["title"] if key=="lesson" else self.lesson[key] if key in ("unit","first","other") else self.book[key])
        self.role.set(self.book["role"])
        self.dictation.set(self.book["dictation"])
        self.script.delete("1.0","end")
        self.script.insert("1.0",self.lesson["script"])
        self.script.edit_reset()
        self.refresh()
    def refresh(self):
        for box,items,index in [(self.booklist,self.books,self.b),(self.lessonlist,self.book["lessons"],self.l)]:
            box.delete(0,"end")
            for i,x in enumerate(items,1):
                box.insert("end",f"  {i:02d}    {x['title']}")
            box.selection_set(index)
            box.see(index)
        self.version.config(text=f"Published revision   {self.book['version']}")
    def commit(self):
        for key,v in self.fields.items():
            target = self.lesson if key in ("lesson","unit","first","other") else self.book
            target["title" if key=="lesson" else key] = v.get().strip()
        self.lesson["script"] = self.script.get("1.0","end-1c")
        self.book.update(role=self.role.get(),dictation=self.dictation.get())
        save(self.db,self.book)
        self.refresh()
        self.status.config(text="Draft saved")
    def pick_book(self,_):
        sel = self.booklist.curselection()
        if sel and sel[0]!=self.b:
            self.commit()
            self.show(sel[0],0)
    def pick_lesson(self,_):
        sel = self.lessonlist.curselection()
        if sel and sel[0]!=self.l:
            self.commit()
            self.show(self.b,sel[0])
    def add_book(self):
        self.commit()
        self.books.append(new_book())
        self.show(len(self.books)-1,0)
    def add_lesson(self):
        self.commit()
        self.book["lessons"].append(dict(new_lesson(),unit=self.lesson["unit"]))
        self.show(self.b,len(self.book["lessons"])-1)
    def move(self,delta):
        items = self.book["lessons"]
        index = self.l + delta
        if 0<=index<len(items):
            self.commit()
            items.insert(index,items.pop(self.l))
            self.show(self.b,index)
            self.commit()
    def remove(self):
        items = self.book["lessons"]
        if len(items)>1 and messagebox.askyesno("Remove lesson","Remove this lesson from the draft?"):
            self.commit()
            items.pop(self.l)
            self.show(self.b,max(0,self.l-1))
            self.commit()
    def exports(self):
        OUT.mkdir(exist_ok=True)
        os.startfile(OUT)
    def start(self,fn):
        self.busy = True
        self.root.attributes("-disabled",True)
        self.status.config(text="Preparing offline audio…")
        def run():
            try:
                self.events.put(("done",fn()))
            except Exception as error:
                self.events.put(("error",str(error)))
        threading.Thread(target=run,daemon=True).start()
    def preview(self):
        self.commit()
        try:
            rows = lines(self.lesson)
            index = len([r for r in self.script.get("1.0","insert lineend").splitlines() if r.strip()])-1
            speaker,text,_ = rows[max(0,index)]
            voice = self.lesson["first" if speaker==rows[0][0] else "other"]
            def play():
                raw,phones = render(text,voice)
                winsound.PlaySound(raw,winsound.SND_MEMORY)
                return "Target sounds   " + " ".join(phones)
            self.start(play)
        except Exception as e:
            messagebox.showerror("Check dialogue",str(e))
    def publish(self):
        self.commit()
        dest = OUT / export_name(self.book)
        self.start(lambda: pack(self.book,dest,lambda s:self.events.put(("status",s))))
    def poll(self):
        while not self.events.empty():
            kind,result = self.events.get()
            if kind=="status":
                self.status.config(text=result)
                continue
            self.busy = False
            self.root.attributes("-disabled",False)
            self.root.lift()
            if kind=="error":
                self.status.config(text="Check the draft and try again")
                messagebox.showerror("Studio",result)
            elif isinstance(result,int):
                self.book["version"] = result
                save(self.db,self.book)
                self.refresh()
                self.status.config(text=f"Published revision {result}   ·   {export_name(self.book)}")
            else:
                self.status.config(text=result)
        self.root.after(120,self.poll)
    def close(self):
        if not self.busy:
            self.commit()
            self.db.close()
            self.root.destroy()

if __name__=="__main__":
    ctypes.windll.user32.SetProcessDPIAware()
    if sys.argv[1:] == ["--self-test"]:
        from studio_check import check
        sys.exit(check(Studio))
    root = tk.Tk()
    try:
        if publisher.FROZEN:
            root.withdraw()
            required = ("publisher.dpapi", "books.sqlite")
            if not all((publisher.PRIVATE / name).is_file() for name in required):
                selected = filedialog.askdirectory(parent=root, mustexist=True,
                    title="Choose the studio-private folder containing books.sqlite and publisher.dpapi")
                if not selected:
                    sys.exit(0)
                publisher.PRIVATE = Path(selected)
                if not all((publisher.PRIVATE / name).is_file() for name in required):
                    raise FileNotFoundError("Choose the original studio-private folder with both books.sqlite and publisher.dpapi.")
        Studio(root)
        root.deiconify()
        root.mainloop()
    except Exception as error:
        messagebox.showerror("English Adventure Studio",str(error))
        raise
