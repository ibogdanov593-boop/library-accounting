"""Графический интерфейс системы учёта библиотеки на Tkinter."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from .database import Database

BG="#f3f5f8"; NAVY="#17243a"; BLUE="#315efb"; MUTED="#697586"; WHITE="#ffffff"

class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.db=Database()
        self.title("Библиотека | Система учёта")
        self.geometry("1180x760")
        self.minsize(980,650)
        self.configure(bg=BG)
        self._style()
        self._header()
        self.tabs=ttk.Notebook(self)
        self.tabs.pack(fill="both",expand=True,padx=22,pady=(0,18))
        self._dashboard_tab()
        self._books_tab()
        self._readers_tab()
        self._loans_tab()
        self.refresh_all()

    def _style(self):
        s=ttk.Style(self); s.theme_use("clam")
        s.configure("TNotebook",background=BG,borderwidth=0)
        s.configure("TNotebook.Tab",padding=(18,11),font=("Segoe UI",10,"bold"),background="#e7ebf2",foreground=NAVY)
        s.map("TNotebook.Tab",background=[("selected",WHITE)],foreground=[("selected",BLUE)])
        s.configure("Treeview",font=("Segoe UI",10),rowheight=32,background=WHITE,fieldbackground=WHITE,foreground=NAVY,borderwidth=0)
        s.configure("Treeview.Heading",font=("Segoe UI",9,"bold"),background="#edf1f7",foreground=MUTED,padding=9)
        s.map("Treeview",background=[("selected","#dce6ff")],foreground=[("selected",NAVY)])
        s.configure("TButton",font=("Segoe UI",9,"bold"),padding=(12,8))
        s.configure("Primary.TButton",background=BLUE,foreground=WHITE)
        s.map("Primary.TButton",background=[("active","#244bd5")])
        s.configure("TLabel",background=BG,font=("Segoe UI",10),foreground=NAVY)
        s.configure("Card.TLabel",background=WHITE,font=("Segoe UI",9),foreground=MUTED)
        s.configure("Metric.TLabel",background=WHITE,font=("Segoe UI",22,"bold"),foreground=NAVY)

    def _header(self):
        head=tk.Frame(self,bg=NAVY,height=92); head.pack(fill="x"); head.pack_propagate(False)
        tk.Label(head,text="▤",font=("Segoe UI",27),fg="#91adff",bg=NAVY).pack(side="left",padx=(25,12))
        block=tk.Frame(head,bg=NAVY); block.pack(side="left",pady=18)
        tk.Label(block,text="LIBRARY DESK",font=("Segoe UI",16,"bold"),fg=WHITE,bg=NAVY).pack(anchor="w")
        tk.Label(block,text="Система управления библиотекой",font=("Segoe UI",9),fg="#b7c3d6",bg=NAVY).pack(anchor="w")
        tk.Label(head,text="УЧЁТ КНИГ  •  ЧИТАТЕЛИ  •  ВЫДАЧИ",font=("Segoe UI",9,"bold"),fg="#b7c3d6",bg=NAVY).pack(side="right",padx=28)

    def _page(self, parent):
        frame=tk.Frame(parent,bg=BG); frame.pack(fill="both",expand=True,padx=18,pady=18); return frame
    def _toolbar(self,parent,title,subtitle):
        top=tk.Frame(parent,bg=BG); top.pack(fill="x",pady=(0,14))
        tk.Label(top,text=title,font=("Segoe UI",19,"bold"),bg=BG,fg=NAVY).pack(anchor="w")
        tk.Label(top,text=subtitle,font=("Segoe UI",9),bg=BG,fg=MUTED).pack(anchor="w",pady=(3,0))
    def _tree(self,parent,columns,headings):
        wrap=tk.Frame(parent,bg=WHITE); wrap.pack(fill="both",expand=True)
        tree=ttk.Treeview(wrap,columns=columns,show="headings")
        for col,heading,width in headings:
            tree.heading(col,text=heading); tree.column(col,width=width,anchor="w")
        sy=ttk.Scrollbar(wrap,orient="vertical",command=tree.yview); tree.configure(yscrollcommand=sy.set)
        tree.pack(side="left",fill="both",expand=True,padx=1,pady=1); sy.pack(side="right",fill="y")
        return tree
    def _search(self,parent,callback):
        v=tk.StringVar()
        e=ttk.Entry(parent,textvariable=v,width=32); e.pack(side="left",padx=(0,8),ipady=5)
        v.trace_add("write",lambda *_:callback(v.get()))
        return e

    def _dashboard_tab(self):
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text="Обзор")
        p=self._page(tab); self._toolbar(p,"Добро пожаловать","Сводка по текущему состоянию библиотеки")
        self.metrics=tk.Frame(p,bg=BG); self.metrics.pack(fill="x",pady=(4,20))
        self.metric_labels={}
        for key,title in [("books","Книг в каталоге"),("copies","Всего экземпляров"),("available","Доступно сейчас"),("readers","Читателей"),("loans","На руках"),("overdue","Просрочено")]:
            card=tk.Frame(self.metrics,bg=WHITE,highlightbackground="#e4e9f0",highlightthickness=1)
            card.pack(side="left",fill="both",expand=True,padx=(0,9),ipady=13)
            tk.Label(card,text=title,bg=WHITE,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w",padx=13,pady=(3,4))
            val=tk.Label(card,text="0",bg=WHITE,fg=NAVY,font=("Segoe UI",22,"bold")); val.pack(anchor="w",padx=13)
            self.metric_labels[key]=val
        tk.Label(p,text="Быстрые действия",font=("Segoe UI",13,"bold"),bg=BG,fg=NAVY).pack(anchor="w",pady=(0,10))
        actions=tk.Frame(p,bg=BG); actions.pack(anchor="w")
        for text,cmd in [("＋ Добавить книгу",lambda:self.tabs.select(1)),("＋ Зарегистрировать читателя",lambda:self.tabs.select(2)),("⇄ Оформить выдачу",lambda:self.tabs.select(3))]:
            ttk.Button(actions,text=text,command=cmd,style="Primary.TButton").pack(side="left",padx=(0,10))

    def _books_tab(self):
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text="Каталог книг")
        p=self._page(tab); self._toolbar(p,"Каталог книг","Книги, авторы, жанры и количество экземпляров")
        bar=tk.Frame(p,bg=BG); bar.pack(fill="x",pady=(0,12))
        self._search(bar,self.refresh_books)
        ttk.Button(bar,text="＋ Добавить книгу",style="Primary.TButton",command=self.book_dialog).pack(side="right",padx=4)
        ttk.Button(bar,text="Автор / жанр",command=self.metadata_dialog).pack(side="right",padx=4)
        ttk.Button(bar,text="Удалить",command=self.delete_book).pack(side="right",padx=4)
        ttk.Button(bar,text="Изменить",command=self.edit_book).pack(side="right",padx=4)
        self.books_tree=self._tree(p,("isbn","title","author","year","genre","total","available"),
            [("isbn","ISBN",145),("title","Название",260),("author","Автор",190),("year","Год",65),("genre","Жанр",140),("total","Всего",70),("available","Доступно",85)])

    def _readers_tab(self):
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text="Читатели")
        p=self._page(tab); self._toolbar(p,"Читатели","Регистрация читателей и управление доступом")
        bar=tk.Frame(p,bg=BG); bar.pack(fill="x",pady=(0,12))
        self._search(bar,self.refresh_readers)
        ttk.Button(bar,text="＋ Новый читатель",style="Primary.TButton",command=self.reader_dialog).pack(side="right",padx=4)
        ttk.Button(bar,text="Текущие выдачи",command=self.show_reader_loans).pack(side="right",padx=4)
        ttk.Button(bar,text="Блокировать / разблокировать",command=self.toggle_reader).pack(side="right",padx=4)
        self.readers_tree=self._tree(p,("id","name","phone","status","registered"),
            [("id","№ билета",90),("name","ФИО читателя",350),("phone","Телефон",190),("status","Статус",130),("registered","Дата регистрации",160)])

    def _loans_tab(self):
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text="Выдача и возврат")
        p=self._page(tab); self._toolbar(p,"Выдачи книг","Срок выдачи — 14 дней · одно продление на 7 дней · максимум 5 книг")
        bar=tk.Frame(p,bg=BG); bar.pack(fill="x",pady=(0,12))
        ttk.Button(bar,text="＋ Выдать книгу",style="Primary.TButton",command=self.issue_dialog).pack(side="left",padx=(0,5))
        ttk.Button(bar,text="Принять возврат",command=self.return_loan).pack(side="left",padx=5)
        ttk.Button(bar,text="Продлить на 7 дней",command=self.renew_loan).pack(side="left",padx=5)
        ttk.Button(bar,text="Обновить",command=self.refresh_loans).pack(side="right")
        self.loan_filter=tk.StringVar(value="active")
        combo=ttk.Combobox(bar,textvariable=self.loan_filter,state="readonly",values=["active","overdue","returned","all"],width=12)
        combo.pack(side="right",padx=8); combo.bind("<<ComboboxSelected>>",lambda e:self.refresh_loans())
        self.loans_tree=self._tree(p,("id","book","reader","issued","due","returned","renewals","status"),
            [("id","№",55),("book","Книга",250),("reader","Читатель",190),("issued","Выдана",95),("due","Вернуть до",100),("returned","Возвращена",105),("renewals","Продлений",85),("status","Состояние",110)])

    def refresh_all(self):
        stats=self.db.stats()
        for k,v in stats.items(): self.metric_labels[k].configure(text=str(v))
        self.refresh_books(); self.refresh_readers(); self.refresh_loans()
    def refresh_books(self,query=""):
        for i in self.books_tree.get_children(): self.books_tree.delete(i)
        for b in self.db.list_books(query):
            self.books_tree.insert("","end",iid=b["isbn"],values=(b["isbn"],b["title"],b["author"],b["year"],b["genre"],b["total_copies"],b["available_copies"]))
    def refresh_readers(self,query=""):
        for i in self.readers_tree.get_children(): self.readers_tree.delete(i)
        for r in self.db.list_readers(query):
            self.readers_tree.insert("","end",iid=str(r["reader_id"]),values=(r["reader_id"],r["full_name"],r["phone"],"Заблокирован" if r["is_blocked"] else "Активен",r["registered_at"]))
    def refresh_loans(self):
        for i in self.loans_tree.get_children(): self.loans_tree.delete(i)
        for l in self.db.list_loans(self.loan_filter.get()):
            state="Возвращена" if l["returned_at"] else ("Просрочена" if l["due_date"] < __import__("datetime").date.today().isoformat() else "На руках")
            self.loans_tree.insert("","end",iid=str(l["loan_id"]),values=(l["loan_id"],l["title"],l["full_name"],l["issued_at"],l["due_date"],l["returned_at"] or "—",l["renewals"],state))
        for k,v in self.db.stats().items(): self.metric_labels[k].configure(text=str(v))

    def book_dialog(self, book=None):
        win=tk.Toplevel(self); win.title("Редактирование книги" if book else "Новая книга"); win.transient(self); win.grab_set(); win.configure(bg=BG)
        frm=tk.Frame(win,bg=WHITE,padx=22,pady=20); frm.pack(fill="both",expand=True,padx=12,pady=12)
        fields=[("ISBN","isbn"),("Название","title"),("Автор","author"),("Год издания","year"),("Жанр","genre"),("Всего экземпляров","total")]
        entries={}
        for idx,(label,key) in enumerate(fields):
            tk.Label(frm,text=label,bg=WHITE,fg=MUTED,font=("Segoe UI",9,"bold")).grid(row=idx,column=0,sticky="w",pady=6)
            if key=="genre":
                e=ttk.Combobox(frm,values=[g["name"] for g in self.db.list_genres()],width=34)
            else: e=ttk.Entry(frm,width=37)
            e.grid(row=idx,column=1,padx=(18,0),pady=6,ipady=4); entries[key]=e
            if book:
                val=book[key] if key in book.keys() else ""
                if key=="author": val=book["author"]
                if key=="genre": val=book["genre"] if book["genre"]!="—" else ""
                e.insert(0,str(val))
        def save():
            try:
                vals={k:e.get().strip() for k,e in entries.items()}
                if not all(vals[k] for k in ("isbn","title","author","year","total")): raise ValueError("Заполните обязательные поля")
                if not vals["year"].isdigit() or not vals["total"].isdigit(): raise ValueError("Год и количество должны быть числами")
                self.db.save_book(vals["isbn"],vals["title"],vals["author"],int(vals["year"]),vals["genre"],int(vals["total"]),editing=bool(book))
                win.destroy(); self.refresh_all()
            except Exception as ex: messagebox.showerror("Не удалось сохранить",str(ex),parent=win)
        ttk.Button(frm,text="Сохранить",style="Primary.TButton",command=save).grid(row=6,column=1,sticky="e",pady=(14,0))
    def selected(self,tree):
        sel=tree.selection()
        if not sel: messagebox.showinfo("Выбор записи","Сначала выберите запись в таблице"); return None
        return sel[0]
    def edit_book(self):
        key=self.selected(self.books_tree)
        if key:
            row=next((x for x in self.db.list_books() if x["isbn"]==key),None)
            if row:self.book_dialog(row)
    def delete_book(self):
        key=self.selected(self.books_tree)
        if key and messagebox.askyesno("Удаление","Удалить выбранную книгу?"):
            try:self.db.delete_book(key);self.refresh_all()
            except Exception as e:messagebox.showerror("Ошибка",str(e))
    def metadata_dialog(self):
        choice=simpledialog.askstring("Справочники","Что добавить? Введите «автор» или «жанр»:")
        if choice and choice.lower().strip() in ("автор","жанр"):
            name=simpledialog.askstring("Новая запись","Введите название:")
            if name:
                try:(self.db.add_author if choice.lower().strip()=="автор" else self.db.add_genre)(name)
                except Exception as e:messagebox.showerror("Ошибка",str(e))
                self.refresh_all()
    def reader_dialog(self):
        name=simpledialog.askstring("Регистрация читателя","ФИО читателя:")
        if not name:return
        phone=simpledialog.askstring("Регистрация читателя","Телефон:",initialvalue="")
        try:self.db.add_reader(name,phone or "");self.refresh_all()
        except Exception as e:messagebox.showerror("Ошибка",str(e))
    def show_reader_loans(self):
        key=self.selected(self.readers_tree)
        if not key: return
        loans=self.db.reader_loans(int(key))
        win=tk.Toplevel(self); win.title("Текущие выдачи читателя"); win.geometry("760x390")
        win.configure(bg=BG)
        tk.Label(win,text="Текущие выдачи",font=("Segoe UI",16,"bold"),bg=BG,fg=NAVY).pack(anchor="w",padx=18,pady=14)
        tree=self._tree(win,("book","isbn","issued","due","renewals"),
            [("book","Книга",250),("isbn","ISBN",150),("issued","Выдана",110),("due","Вернуть до",110),("renewals","Продлений",90)])
        for l in loans:
            tree.insert("","end",values=(l["title"],l["isbn"],l["issued_at"],l["due_date"],l["renewals"]))
        if not loans: tk.Label(win,text="У читателя нет книг на руках",bg=BG,fg=MUTED).pack(pady=12)

    def toggle_reader(self):
        key=self.selected(self.readers_tree)
        if key:
            try:self.db.toggle_reader(int(key));self.refresh_all()
            except Exception as e:messagebox.showerror("Ошибка",str(e))
    def issue_dialog(self):
        readers=self.db.list_readers(); books=[b for b in self.db.list_books() if b["available_copies"]>0]
        if not readers or not books:
            messagebox.showinfo("Выдача","Для выдачи нужны зарегистрированный читатель и доступная книга");return
        win=tk.Toplevel(self);win.title("Оформить выдачу");win.grab_set();win.configure(bg=WHITE)
        frm=tk.Frame(win,bg=WHITE,padx=20,pady=20);frm.pack()
        tk.Label(frm,text="Читатель",bg=WHITE).grid(row=0,column=0,sticky="w",pady=8)
        rmap={f'{r["reader_id"]} — {r["full_name"]}':r["reader_id"] for r in readers}
        bmap={f'{b["isbn"]} — {b["title"]} (доступно: {b["available_copies"]})':b["isbn"] for b in books}
        rv=tk.StringVar(value=next(iter(rmap)));bv=tk.StringVar(value=next(iter(bmap)))
        ttk.Combobox(frm,textvariable=rv,values=list(rmap),state="readonly",width=48).grid(row=0,column=1,pady=8)
        tk.Label(frm,text="Книга",bg=WHITE).grid(row=1,column=0,sticky="w",pady=8)
        ttk.Combobox(frm,textvariable=bv,values=list(bmap),state="readonly",width=48).grid(row=1,column=1,pady=8)
        def go():
            try:self.db.issue(rmap[rv.get()],bmap[bv.get()]);win.destroy();self.refresh_all();messagebox.showinfo("Готово","Выдача успешно оформлена")
            except Exception as e:messagebox.showerror("Невозможно выдать",str(e),parent=win)
        ttk.Button(frm,text="Оформить выдачу",style="Primary.TButton",command=go).grid(row=2,column=1,sticky="e",pady=12)
    def return_loan(self):
        key=self.selected(self.loans_tree)
        if key:
            try:self.db.return_loan(int(key));self.refresh_all();messagebox.showinfo("Готово","Возврат оформлен")
            except Exception as e:messagebox.showerror("Ошибка",str(e))
    def renew_loan(self):
        key=self.selected(self.loans_tree)
        if key:
            try:self.db.renew(int(key));self.refresh_all();messagebox.showinfo("Готово","Срок продлён на 7 дней")
            except Exception as e:messagebox.showerror("Ошибка",str(e))

def run():
    LibraryApp().mainloop()
