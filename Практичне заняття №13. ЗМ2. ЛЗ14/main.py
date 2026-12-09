import re
import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import date, datetime

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


DB_NAME = "automatch.db"

FUEL_TYPES = ("Бензин", "Дизель", "Гібрид", "Електро", "Газ / Бензин")
GEARBOX_TYPES = ("Автомат", "Механіка", "Робот (DSG)", "Варіатор")


class AutoMatchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoMatch — Система купівлі автомобілів")
        self.root.geometry("1140x680")
        self.root.minsize(1040, 620)

        self.conn = sqlite3.connect(DB_NAME)
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.current_photo_bytes = None
        self.photo_image_ref = None

        self.register_validators()
        self.init_db()
        self.build_ui()
        self.refresh_all()

    #ВАЛІДАТОРИ ВВОДУ З КЛАВІАТУРИ
    def register_validators(self):
        self.vcmd_year = (self.root.register(lambda s: self._val_digits(s, 4)), "%P")
        self.vcmd_mileage = (self.root.register(lambda s: self._val_digits(s, 4)), "%P")
        self.vcmd_price = (self.root.register(lambda s: self._val_float(s, 10)), "%P")
        self.vcmd_phone = (self.root.register(self._val_phone_keystroke), "%P")
        self.vcmd_name = (self.root.register(lambda s: self._val_letters(s, 60)), "%P")
        self.vcmd_city = (self.root.register(lambda s: self._val_letters(s, 30)), "%P")

    @staticmethod
    def _val_digits(new_val, max_len):
        if len(new_val) > int(max_len):
            return False
        return new_val == "" or new_val.isdigit()

    @staticmethod
    def _val_float(new_val, max_len):
        if len(new_val) > int(max_len):
            return False
        if new_val == "":
            return True
        return bool(re.fullmatch(r"\d+(\.\d{0,2})?", new_val))

    @staticmethod
    def _val_phone_keystroke(new_val):
        if len(new_val) > 13:
            return False
        if new_val in ("", "+"):
            return True
        return bool(re.fullmatch(r"\+?\d+", new_val))

    @staticmethod
    def _val_letters(new_val, max_len):
        if len(new_val) > int(max_len):
            return False
        if new_val == "":
            return True
        return bool(re.fullmatch(r"[А-ЯІЇЄҐа-яіїєґA-Za-z'’\-\s]+", new_val))

    #1. СТВОРЕННЯ ТА НАПОВНЕННЯ БД
    def init_db(self):
        cur = self.conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS Автомобілі (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                марка_модель TEXT NOT NULL,
                рік INTEGER NOT NULL,
                паливо TEXT NOT NULL,
                кпп TEXT NOT NULL,
                пробіг INTEGER NOT NULL,
                ціна REAL NOT NULL,
                опис TEXT,
                фото BLOB
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS Клієнти (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                піб TEXT NOT NULL,
                телефон TEXT NOT NULL UNIQUE,
                місто TEXT NOT NULL,
                інфо TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS Угоди_купівлі (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                авто_id INTEGER NOT NULL,
                клієнт_id INTEGER NOT NULL,
                дата_оформлення TEXT NOT NULL,
                оплачено INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (авто_id) REFERENCES Автомобілі(id) ON DELETE CASCADE,
                FOREIGN KEY (клієнт_id) REFERENCES Клієнти(id) ON DELETE CASCADE
            )
        """)

        cur.execute("SELECT COUNT(*) FROM Автомобілі")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                """INSERT INTO Автомобілі
                   (марка_модель, рік, паливо, кпп, пробіг, ціна, опис)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    ("Volkswagen Passat B8", 2018, "Дизель", "Робот (DSG)", 145, 16500.0, "Двигун 2.0 TDI, рідний пробіг, повна сервісна історія, адаптивний круїз."),
                    ("Ford Fusion", 2017, "Бензин", "Автомат", 118, 13200.0, "Двигун 2.5 атмосферний, гідротрансформатор, клімат-контроль, камера заднього виду."),
                    ("Toyota Camry 70", 2020, "Гібрид", "Варіатор", 82, 23800.0, "Гібрид 2.5, максимальна комплектація, шкіряний салон, один власник в Україні."),
                    ("Skoda Octavia A7", 2019, "Дизель", "Механіка", 160, 14900.0, "Двигун 1.6 TDI, кузов універсал, парктроніки, двозонний клімат-контроль."),
                    ("Renault Megane IV", 2018, "Дизель", "Робот (DSG)", 152, 11800.0, "Двигун 1.5 dCi, витрата пального 4.5 л/100 км, навігація R-Link, без підкрасів."),
                    ("Mazda CX-5", 2019, "Бензин", "Автомат", 94, 21500.0, "Двигун 2.5 Skyactiv, повний привід AWD, підігрів керма та всіх сидінь."),
                    ("Hyundai Tucson", 2021, "Бензин", "Автомат", 64, 22900.0, "Двигун 2.0, LED-оптика, утримання в смузі, офіційне дилерське обслуговування."),
                    ("BMW 320d F30", 2016, "Дизель", "Автомат", 175, 17400.0, "Двигун 2.0, задній привід, 8-ступенева АКПП ZF, зовнішній М-пакет, без ДТП."),
                    ("Audi A4 B9", 2017, "Бензин", "Робот (DSG)", 130, 18900.0, "Двигун 2.0 TFSI, повний привід quattro, віртуальна панель приладів, S-line."),
                    ("Nissan Leaf", 2019, "Електро", "Автомат", 71, 14500.0, "Батарея 40 кВт·год (залишок SOH 89%), тепловий насос, запас ходу 240 км."),
                ]
            )

        cur.execute("SELECT COUNT(*) FROM Клієнти")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO Клієнти (піб, телефон, місто, інфо) VALUES (?, ?, ?, ?)",
                [
                    ("Коваленко Олег Іванович", "+380671234567", "Київ", "Паспорт КМ №123456, зацікавлений у купівлі дизельного седана."),
                    ("Мельник Андрій Петрович", "+380509876543", "Львів", "Постійний клієнт, оплата безготівковим розрахунком."),
                    ("Бондаренко Ірина Сергіївна", "+380935554433", "Бровари", "Шукає гібридне авто з невеликим пробігом та прозорою історією."),
                    ("Ткаченко Дмитро Олександрович", "+380662345678", "Київ", "Розглядає місткий універсал для сімейних поїздок."),
                    ("Кравчук Наталія Вікторівна", "+380973456789", "Вінниця", "Перше власне авто, обов'язкова автоматична коробка передач."),
                    ("Шевченко Тарас Миколайович", "+380504567890", "Полтава", "Цікавиться кросоверами з повним приводом."),
                    ("Олійник Максим Володимирович", "+380635678901", "Чернігів", "Купівля за готівку, готовий до швидкого переоформлення в СЦ МВС."),
                    ("Савченко Олена Григорівна", "+380986789012", "Київ", "Шукає компактне міське авто або електромобіль."),
                    ("Поліщук Артем Юрійович", "+380687890123", "Житомир", "Порівнює дизельні моделі німецького виробництва."),
                    ("Мороз Вікторія Богданівна", "+380958901234", "Івано-Франківськ", "Планує покупку в кредит через банк-партнер."),
                ]
            )

        cur.execute("SELECT COUNT(*) FROM Угоди_купівлі")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO Угоди_купівлі (авто_id, клієнт_id, дата_оформлення, оплачено) VALUES (?, ?, ?, ?)",
                [
                    (1, 1, "2026-11-18", 1),
                    (3, 3, "2026-11-21", 1),
                    (4, 4, "2026-11-24", 1),
                    (2, 5, "2026-11-27", 0),
                    (6, 6, "2026-11-30", 1),
                    (5, 2, "2026-12-02", 1),
                    (8, 9, "2026-12-04", 0),
                    (10, 8, "2026-12-05", 1),
                    (7, 7, "2026-12-07", 1),
                    (9, 10, "2026-12-09", 0),
                ]
            )

        self.conn.commit()

    #2. ПОБУДОВА ІНТЕРФЕЙСУ (GUI)
    def build_ui(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_cars = ttk.Frame(self.notebook)
        self.tab_clients = ttk.Frame(self.notebook)
        self.tab_deals = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_cars, text="1. Каталог автомобілів")
        self.notebook.add(self.tab_clients, text="2. Клієнти")
        self.notebook.add(self.tab_deals, text="3. Угоди купівлі")

        self.build_cars_tab()
        self.build_clients_tab()
        self.build_deals_tab()

    #ВКЛАДКА 1: АВТОМОБІЛІ
    def build_cars_tab(self):
        top_frame = ttk.Frame(self.tab_cars)
        top_frame.pack(fill="both", expand=True, padx=5, pady=5)

        left_frame = ttk.LabelFrame(top_frame, text="Таблиця «Автомобілі»")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        cols = ("id", "марка_модель", "рік", "паливо", "кпп", "пробіг", "ціна")
        self.tree_cars = ttk.Treeview(left_frame, columns=cols, show="headings", height=11)
        self.tree_cars.heading("id", text="Код")
        self.tree_cars.heading("марка_модель", text="Марка та модель")
        self.tree_cars.heading("рік", text="Рік")
        self.tree_cars.heading("паливо", text="Паливо")
        self.tree_cars.heading("кпп", text="Тип КПП")
        self.tree_cars.heading("пробіг", text="Пробіг (тис. км)")
        self.tree_cars.heading("ціна", text="Ціна ($)")

        self.tree_cars.column("id", width=45, anchor="center")
        self.tree_cars.column("марка_модель", width=185)
        self.tree_cars.column("рік", width=60, anchor="center")
        self.tree_cars.column("паливо", width=95, anchor="center")
        self.tree_cars.column("кпп", width=105, anchor="center")
        self.tree_cars.column("пробіг", width=110, anchor="center")
        self.tree_cars.column("ціна", width=90, anchor="e")
        self.tree_cars.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree_cars.bind("<<TreeviewSelect>>", self.on_car_select)

        # Права частина: Фотографія
        right_frame = ttk.LabelFrame(top_frame, text="Фотографія автомобіля (BLOB)")
        right_frame.pack(side="right", fill="y", padx=(5, 0))

        photo_box = tk.Frame(right_frame, width=250, height=195, bg="#e9ecef", relief="groove", bd=2)
        photo_box.pack(padx=10, pady=8)
        photo_box.pack_propagate(False)

        self.lbl_photo = tk.Label(
            photo_box,
            text="Немає фото\n(оберіть авто або\nзавантажте файл)",
            bg="#e9ecef"
        )
        self.lbl_photo.pack(fill="both", expand=True)

        ttk.Button(right_frame, text="Завантажити фото з диска", command=self.load_photo_from_disk).pack(fill="x", padx=10, pady=3)
        ttk.Button(right_frame, text="Зберегти фото в БД для авто", command=self.save_photo_to_db).pack(fill="x", padx=10, pady=3)

        # Нижня частина: Характеристики + Memo-опис
        bottom_frame = ttk.Frame(self.tab_cars)
        bottom_frame.pack(fill="x", padx=5, pady=5)

        form_frame = ttk.LabelFrame(bottom_frame, text="Параметри автомобіля (захист від некоректного вводу)")
        form_frame.pack(side="left", fill="y", padx=(0, 5))

        ttk.Label(form_frame, text="Марка і модель *:").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.ent_car_model = ttk.Entry(form_frame, width=24)
        self.ent_car_model.grid(row=0, column=1, padx=6, pady=4)

        ttk.Label(form_frame, text="Рік (1950–2026) *:").grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.ent_car_year = ttk.Entry(form_frame, width=24, validate="key", validatecommand=self.vcmd_year)
        self.ent_car_year.grid(row=1, column=1, padx=6, pady=4)

        ttk.Label(form_frame, text="Ціна ($) *:").grid(row=2, column=0, sticky="w", padx=6, pady=4)
        self.ent_car_price = ttk.Entry(form_frame, width=24, validate="key", validatecommand=self.vcmd_price)
        self.ent_car_price.grid(row=2, column=1, padx=6, pady=4)

        ttk.Label(form_frame, text="Тип пального *:").grid(row=0, column=2, sticky="w", padx=6, pady=4)
        self.cmb_car_fuel = ttk.Combobox(form_frame, values=FUEL_TYPES, state="readonly", width=18)
        self.cmb_car_fuel.current(0)
        self.cmb_car_fuel.grid(row=0, column=3, padx=6, pady=4)

        ttk.Label(form_frame, text="Тип КПП *:").grid(row=1, column=2, sticky="w", padx=6, pady=4)
        self.cmb_car_gearbox = ttk.Combobox(form_frame, values=GEARBOX_TYPES, state="readonly", width=18)
        self.cmb_car_gearbox.current(0)
        self.cmb_car_gearbox.grid(row=1, column=3, padx=6, pady=4)

        ttk.Label(form_frame, text="Пробіг (тис. км) *:").grid(row=2, column=2, sticky="w", padx=6, pady=4)
        self.ent_car_mileage = ttk.Entry(form_frame, width=21, validate="key", validatecommand=self.vcmd_mileage)
        self.ent_car_mileage.grid(row=2, column=3, padx=6, pady=4)

        btn_box = ttk.Frame(form_frame)
        btn_box.grid(row=3, column=0, columnspan=4, pady=8)
        ttk.Button(btn_box, text="+ Додати авто", command=self.add_car).pack(side="left", padx=5)
        ttk.Button(btn_box, text="Зберегти зміни обраного", command=self.update_car).pack(side="left", padx=5)
        ttk.Button(btn_box, text="Видалити обране", command=self.delete_car).pack(side="left", padx=5)
        ttk.Button(btn_box, text="Очистити поля", command=self.clear_car_form).pack(side="left", padx=5)

        memo_frame = ttk.LabelFrame(bottom_frame, text="Додатковий опис та комплектація (аналог DBMemo)")
        memo_frame.pack(side="right", fill="both", expand=True)

        self.txt_car_desc = tk.Text(memo_frame, height=7, width=38, wrap="word")
        self.txt_car_desc.pack(fill="both", expand=True, padx=6, pady=6)

    #ВКЛАДКА 2: КЛІЄНТИ
    def build_clients_tab(self):
        left_frame = ttk.LabelFrame(self.tab_clients, text="Таблиця «Клієнти»")
        left_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        cols = ("id", "піб", "телефон", "місто")
        self.tree_clients = ttk.Treeview(left_frame, columns=cols, show="headings")
        self.tree_clients.heading("id", text="Код")
        self.tree_clients.heading("піб", text="ПІБ клієнта")
        self.tree_clients.heading("телефон", text="Телефон")
        self.tree_clients.heading("місто", text="Місто")

        self.tree_clients.column("id", width=55, anchor="center")
        self.tree_clients.column("піб", width=230)
        self.tree_clients.column("телефон", width=135, anchor="center")
        self.tree_clients.column("місто", width=120, anchor="center")
        self.tree_clients.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree_clients.bind("<<TreeviewSelect>>", self.on_client_select)

        right_frame = ttk.Frame(self.tab_clients)
        right_frame.pack(side="right", fill="y", padx=5, pady=5)

        form_frame = ttk.LabelFrame(right_frame, text="Дані клієнта (тільки літери / 10–12 цифр)")
        form_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(form_frame, text="Прізвище та Ім'я *:").grid(row=0, column=0, sticky="w", padx=6, pady=5)
        self.ent_client_name = ttk.Entry(form_frame, width=28, validate="key", validatecommand=self.vcmd_name)
        self.ent_client_name.grid(row=0, column=1, padx=6, pady=5)

        ttk.Label(form_frame, text="Телефон (+380... / 0...) *:").grid(row=1, column=0, sticky="w", padx=6, pady=5)
        self.ent_client_phone = ttk.Entry(form_frame, width=28, validate="key", validatecommand=self.vcmd_phone)
        self.ent_client_phone.grid(row=1, column=1, padx=6, pady=5)

        ttk.Label(form_frame, text="Місто *:").grid(row=2, column=0, sticky="w", padx=6, pady=5)
        self.ent_client_city = ttk.Entry(form_frame, width=28, validate="key", validatecommand=self.vcmd_city)
        self.ent_client_city.grid(row=2, column=1, padx=6, pady=5)

        btn_c_box = ttk.Frame(form_frame)
        btn_c_box.grid(row=3, column=0, columnspan=2, pady=8)
        ttk.Button(btn_c_box, text="+ Додати клієнта", command=self.add_client).pack(side="left", padx=5)
        ttk.Button(btn_c_box, text="Видалити клієнта", command=self.delete_client).pack(side="left", padx=5)

        memo_frame = ttk.LabelFrame(right_frame, text="Паспортні дані та примітки (аналог DBMemo)")
        memo_frame.pack(fill="both", expand=True)
        self.txt_client_info = tk.Text(memo_frame, height=9, width=42, wrap="word")
        self.txt_client_info.pack(fill="both", expand=True, padx=6, pady=6)

    #ВКЛАДКА 3: УГОДИ КУПІВЛІ
    def build_deals_tab(self):
        top_frame = ttk.LabelFrame(self.tab_deals, text="Оформлення угоди (Поля підстановки Lookup)")
        top_frame.pack(fill="x", padx=5, pady=5)

        ttk.Label(top_frame, text="Автомобіль (Lookup):").grid(row=0, column=0, padx=6, pady=8, sticky="w")
        self.cmb_deal_car = ttk.Combobox(top_frame, state="readonly", width=34)
        self.cmb_deal_car.grid(row=0, column=1, padx=6, pady=8)

        ttk.Label(top_frame, text="Клієнт (Lookup):").grid(row=0, column=2, padx=6, pady=8, sticky="w")
        self.cmb_deal_client = ttk.Combobox(top_frame, state="readonly", width=34)
        self.cmb_deal_client.grid(row=0, column=3, padx=6, pady=8)

        ttk.Label(top_frame, text="Дата (РРРР-ММ-ДД):").grid(row=1, column=0, padx=6, pady=5, sticky="w")
        self.ent_deal_date = ttk.Entry(top_frame, width=16)
        self.ent_deal_date.insert(0, str(date.today()))
        self.ent_deal_date.grid(row=1, column=1, padx=6, pady=5, sticky="w")

        self.var_deal_paid = tk.IntVar(value=1)
        ttk.Checkbutton(top_frame, text="Оплачено повністю", variable=self.var_deal_paid).grid(row=1, column=2, padx=6, pady=5, sticky="w")

        btn_frame = ttk.Frame(top_frame)
        btn_frame.grid(row=1, column=3, padx=6, pady=5, sticky="e")
        ttk.Button(btn_frame, text="+ Оформити покупку", command=self.add_deal).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="Видалити угоду", command=self.delete_deal).pack(side="left", padx=4)

        grid_frame = ttk.LabelFrame(self.tab_deals, text="Таблиця «Угоди_купівлі» (з підстановкою назв замість кодів)")
        grid_frame.pack(fill="both", expand=True, padx=5, pady=5)

        cols = ("id", "авто", "характеристики", "ціна", "клієнт", "дата", "статус")
        self.tree_deals = ttk.Treeview(grid_frame, columns=cols, show="headings")
        self.tree_deals.heading("id", text="Код")
        self.tree_deals.heading("авто", text="Автомобіль (Lookup)")
        self.tree_deals.heading("характеристики", text="Паливо / КПП")
        self.tree_deals.heading("ціна", text="Сума ($)")
        self.tree_deals.heading("клієнт", text="Покупець (Lookup)")
        self.tree_deals.heading("дата", text="Дата")
        self.tree_deals.heading("статус", text="Оплачено")

        self.tree_deals.column("id", width=55, anchor="center")
        self.tree_deals.column("авто", width=190)
        self.tree_deals.column("характеристики", width=155, anchor="center")
        self.tree_deals.column("ціна", width=90, anchor="e")
        self.tree_deals.column("клієнт", width=215)
        self.tree_deals.column("дата", width=105, anchor="center")
        self.tree_deals.column("статус", width=85, anchor="center")
        self.tree_deals.pack(fill="both", expand=True, padx=5, pady=5)

    #3. ЗАВАНТАЖЕННЯ ДАНИХ
    def refresh_all(self):
        self.load_cars()
        self.load_clients()
        self.load_deals()

    def load_cars(self):
        for row in self.tree_cars.get_children():
            self.tree_cars.delete(row)

        cur = self.conn.cursor()
        cur.execute("SELECT id, марка_модель, рік, паливо, кпп, пробіг, ціна FROM Автомобілі")
        rows = cur.fetchall()
        for r in rows:
            self.tree_cars.insert("", "end", values=r)

        self.cmb_deal_car["values"] = [f"{r[0]} — {r[1]} ({r[2]}, {r[4]})" for r in rows]
        if rows:
            self.cmb_deal_car.current(0)

    def load_clients(self):
        for row in self.tree_clients.get_children():
            self.tree_clients.delete(row)

        cur = self.conn.cursor()
        cur.execute("SELECT id, піб, телефон, місто FROM Клієнти")
        rows = cur.fetchall()
        for r in rows:
            self.tree_clients.insert("", "end", values=r)

        self.cmb_deal_client["values"] = [f"{r[0]} — {r[1]} ({r[2]})" for r in rows]
        if rows:
            self.cmb_deal_client.current(0)

    def load_deals(self):
        for row in self.tree_deals.get_children():
            self.tree_deals.delete(row)

        cur = self.conn.cursor()
        cur.execute("""
            SELECT u.id,
                   a.марка_модель,
                   a.паливо || ' / ' || a.кпп,
                   a.ціна,
                   k.піб,
                   u.дата_оформлення,
                   CASE WHEN u.оплачено = 1 THEN 'Так' ELSE 'Резерв' END
            FROM Угоди_купівлі u
            JOIN Автомобілі a ON u.авто_id = a.id
            JOIN Клієнти k ON u.клієнт_id = k.id
        """)
        for r in cur.fetchall():
            self.tree_deals.insert("", "end", values=r)

    #4. ПЕРЕВІРКА І ОБРОБКА АВТО
    def validate_car_fields(self):
        model = " ".join(self.ent_car_model.get().split())
        year_str = self.ent_car_year.get().strip()
        price_str = self.ent_car_price.get().strip()
        mileage_str = self.ent_car_mileage.get().strip()
        fuel = self.cmb_car_fuel.get()
        gearbox = self.cmb_car_gearbox.get()
        desc = self.txt_car_desc.get("1.0", tk.END).strip()

        if len(model) < 2 or not any(ch.isalpha() for ch in model):
            messagebox.showerror("Помилка вводу", "Вкажи коректну марку та модель авто (мінімум 2 символи, мають бути літери)!")
            self.ent_car_model.focus()
            return None

        if not year_str:
            messagebox.showerror("Помилка вводу", "Вкажи рік випуску автомобіля!")
            self.ent_car_year.focus()
            return None

        year = int(year_str)
        current_year = date.today().year
        if not (1950 <= year <= current_year):
            messagebox.showerror("Помилка вводу", f"Рік випуску має бути в межах від 1950 до {current_year}!")
            self.ent_car_year.focus()
            return None

        if not price_str:
            messagebox.showerror("Помилка вводу", "Вкажи ціну автомобіля!")
            self.ent_car_price.focus()
            return None

        price = float(price_str)
        if not (100 <= price <= 5_000_000):
            messagebox.showerror("Помилка вводу", "Ціна має бути від 100 $ до 5 000 000 $!")
            self.ent_car_price.focus()
            return None

        if not mileage_str:
            messagebox.showerror("Помилка вводу", "Вкажи пробіг автомобіля (у тис. км, наприклад 0 для нового авто)!")
            self.ent_car_mileage.focus()
            return None

        mileage = int(mileage_str)
        if not (0 <= mileage <= 2000):
            messagebox.showerror("Помилка вводу", "Пробіг має бути від 0 до 2000 тис. км!")
            self.ent_car_mileage.focus()
            return None

        if fuel not in FUEL_TYPES or gearbox not in GEARBOX_TYPES:
            messagebox.showerror("Помилка вводу", "Обери тип пального та КПП зі списку!")
            return None

        if len(desc) > 1000:
            messagebox.showerror("Помилка вводу", "Опис занадто довгий (максимум 1000 символів)!")
            return None

        return model, year, fuel, gearbox, mileage, price, desc

    def on_car_select(self, event):
        selected = self.tree_cars.selection()
        if not selected:
            return
        car_id = self.tree_cars.item(selected[0])["values"][0]

        cur = self.conn.cursor()
        cur.execute(
            "SELECT марка_модель, рік, паливо, кпп, пробіг, ціна, опис, фото FROM Автомобілі WHERE id = ?",
            (car_id,)
        )
        row = cur.fetchone()
        if not row:
            return

        model, year, fuel, gearbox, mileage, price, desc, blob = row

        self.ent_car_model.delete(0, tk.END)
        self.ent_car_model.insert(0, model)

        self.ent_car_year.delete(0, tk.END)
        self.ent_car_year.insert(0, str(year))

        self.ent_car_price.delete(0, tk.END)
        self.ent_car_price.insert(0, str(price))

        self.ent_car_mileage.delete(0, tk.END)
        self.ent_car_mileage.insert(0, str(mileage))

        if fuel in FUEL_TYPES:
            self.cmb_car_fuel.set(fuel)
        if gearbox in GEARBOX_TYPES:
            self.cmb_car_gearbox.set(gearbox)

        self.txt_car_desc.delete("1.0", tk.END)
        if desc:
            self.txt_car_desc.insert("1.0", desc)

        self.current_photo_bytes = blob
        self.display_photo_bytes(blob)

    def clear_car_form(self):
        for item in self.tree_cars.selection():
            self.tree_cars.selection_remove(item)
        self.ent_car_model.delete(0, tk.END)
        self.ent_car_year.delete(0, tk.END)
        self.ent_car_price.delete(0, tk.END)
        self.ent_car_mileage.delete(0, tk.END)
        self.cmb_car_fuel.current(0)
        self.cmb_car_gearbox.current(0)
        self.txt_car_desc.delete("1.0", tk.END)
        self.current_photo_bytes = None
        self.photo_image_ref = None
        self.lbl_photo.config(image="", text="Немає фото\n(оберіть авто або\nзавантажте файл)")

    def display_photo_bytes(self, blob):
        if not blob:
            self.lbl_photo.config(image="", text="Фото відсутнє в БД")
            self.photo_image_ref = None
            return

        try:
            if HAS_PIL:
                import io
                img = Image.open(io.BytesIO(blob))
                img.thumbnail((240, 185))
                self.photo_image_ref = ImageTk.PhotoImage(img)
            else:
                self.photo_image_ref = tk.PhotoImage(data=blob)
            self.lbl_photo.config(image=self.photo_image_ref, text="")
        except Exception:
            self.lbl_photo.config(
                image="",
                text="Фото збережено в БД\n(для перегляду JPG встанови:\npip install pillow)"
            )

    def load_photo_from_disk(self):
        file_path = filedialog.askopenfilename(
            title="Виберіть фотографію автомобіля",
            filetypes=[("Зображення", "*.png *.jpg *.jpeg *.gif"), ("Усі файли", "*.*")]
        )
        if not file_path:
            return

        with open(file_path, "rb") as f:
            self.current_photo_bytes = f.read()

        self.display_photo_bytes(self.current_photo_bytes)

    def save_photo_to_db(self):
        selected = self.tree_cars.selection()
        if not selected:
            messagebox.showwarning("Увага", "Спочатку вибери автомобіль у таблиці!")
            return
        if not self.current_photo_bytes:
            messagebox.showwarning("Увага", "Спочатку завантаж фото з диска!")
            return

        car_id = self.tree_cars.item(selected[0])["values"][0]
        cur = self.conn.cursor()
        cur.execute("UPDATE Автомобілі SET фото = ? WHERE id = ?", (self.current_photo_bytes, car_id))
        self.conn.commit()
        messagebox.showinfo("Готово", "Фотографію успішно збережено в базу даних!")

    def add_car(self):
        data = self.validate_car_fields()
        if not data:
            return

        model, year, fuel, gearbox, mileage, price, desc = data
        cur = self.conn.cursor()
        cur.execute(
            """INSERT INTO Автомобілі
               (марка_модель, рік, паливо, кпп, пробіг, ціна, опис, фото)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (model, year, fuel, gearbox, mileage, price, desc, self.current_photo_bytes)
        )
        self.conn.commit()
        self.clear_car_form()
        self.refresh_all()
        messagebox.showinfo("Успіх", f"Автомобіль «{model}» додано до каталогу!")

    def update_car(self):
        selected = self.tree_cars.selection()
        if not selected:
            messagebox.showwarning("Увага", "Вибери автомобіль у таблиці для оновлення!")
            return

        data = self.validate_car_fields()
        if not data:
            return

        car_id = self.tree_cars.item(selected[0])["values"][0]
        model, year, fuel, gearbox, mileage, price, desc = data

        cur = self.conn.cursor()
        cur.execute(
            """UPDATE Автомобілі
               SET марка_модель = ?, рік = ?, паливо = ?, кпп = ?, пробіг = ?, ціна = ?, опис = ?
               WHERE id = ?""",
            (model, year, fuel, gearbox, mileage, price, desc, car_id)
        )
        self.conn.commit()
        self.refresh_all()
        messagebox.showinfo("Збережено", "Дані автомобіля оновлено!")

    def delete_car(self):
        selected = self.tree_cars.selection()
        if not selected:
            messagebox.showwarning("Увага", "Вибери автомобіль у таблиці!")
            return

        values = self.tree_cars.item(selected[0])["values"]
        if not messagebox.askyesno("Підтвердження", f"Видалити автомобіль «{values[1]}» та пов'язані з ним угоди?"):
            return

        cur = self.conn.cursor()
        cur.execute("DELETE FROM Автомобілі WHERE id = ?", (values[0],))
        self.conn.commit()
        self.clear_car_form()
        self.refresh_all()

    #5. ПЕРЕВІРКА І ОБРОБКА КЛІЄНТІВ
    def on_client_select(self, event):
        selected = self.tree_clients.selection()
        if not selected:
            return
        client_id = self.tree_clients.item(selected[0])["values"][0]

        cur = self.conn.cursor()
        cur.execute("SELECT інфо FROM Клієнти WHERE id = ?", (client_id,))
        row = cur.fetchone()
        self.txt_client_info.delete("1.0", tk.END)
        if row and row[0]:
            self.txt_client_info.insert("1.0", row[0])

    def add_client(self):
        name = " ".join(self.ent_client_name.get().split())
        raw_phone = self.ent_client_phone.get().strip()
        city = " ".join(self.ent_client_city.get().split())
        info = self.txt_client_info.get("1.0", tk.END).strip()

        # Перевірка ПІБ: мінімум 2 слова, тільки літери, дефіс або апостроф
        if not re.fullmatch(r"[А-ЯІЇЄҐа-яіїєґA-Za-z'’\-]{2,}(?:\s+[А-ЯІЇЄҐа-яіїєґA-Za-z'’\-]{2,})+", name):
            messagebox.showerror(
                "Помилка вводу",
                "Введи коректні Прізвище та Ім'я (мінімум 2 слова, лише літери, без цифр)!"
            )
            self.ent_client_name.focus()
            return

        # Перевірка телефону: +380XXXXXXXXX (12 цифр) або 0XXXXXXXXX (10 цифр)
        if re.fullmatch(r"\+380\d{9}", raw_phone):
            phone = raw_phone
        elif re.fullmatch(r"0\d{9}", raw_phone):
            phone = "+38" + raw_phone
        else:
            messagebox.showerror(
                "Помилка номера телефону",
                "Неправильна кількість цифр у номері!\n\n"
                "Допустимі формати:\n"
                "• +380XXXXXXXXX (12 цифр разом із кодом країни)\n"
                "• 0XXXXXXXXX (10 цифр)"
            )
            self.ent_client_phone.focus()
            return

        if len(city) < 2:
            messagebox.showerror("Помилка вводу", "Вкажи коректну назву міста (мінімум 2 літери)!")
            self.ent_client_city.focus()
            return

        if len(info) > 1000:
            messagebox.showerror("Помилка вводу", "Примітка занадто довга (максимум 1000 символів)!")
            return

        try:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO Клієнти (піб, телефон, місто, інфо) VALUES (?, ?, ?, ?)",
                (name, phone, city, info)
            )
            self.conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror("Дублікат", f"Клієнт із номером {phone} вже існує в базі!")
            return

        self.ent_client_name.delete(0, tk.END)
        self.ent_client_phone.delete(0, tk.END)
        self.ent_client_city.delete(0, tk.END)
        self.txt_client_info.delete("1.0", tk.END)
        self.refresh_all()
        messagebox.showinfo("Успіх", f"Клієнта «{name}» додано!")

    def delete_client(self):
        selected = self.tree_clients.selection()
        if not selected:
            messagebox.showwarning("Увага", "Вибери клієнта у таблиці!")
            return

        values = self.tree_clients.item(selected[0])["values"]
        if not messagebox.askyesno("Підтвердження", f"Видалити клієнта «{values[1]}» та його угоди?"):
            return

        cur = self.conn.cursor()
        cur.execute("DELETE FROM Клієнти WHERE id = ?", (values[0],))
        self.conn.commit()
        self.txt_client_info.delete("1.0", tk.END)
        self.refresh_all()

    #6. ПЕРЕВІРКА І ОБРОБКА УГОД
    def add_deal(self):
        car_val = self.cmb_deal_car.get()
        client_val = self.cmb_deal_client.get()
        deal_date_str = self.ent_deal_date.get().strip()

        if not car_val or not client_val:
            messagebox.showerror("Помилка", "У базі має бути хоча б одне авто і один клієнт!")
            return

        try:
            parsed_date = datetime.strptime(deal_date_str, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showerror("Помилка дати", "Введи дату у форматі РРРР-ММ-ДД (наприклад, 2026-12-09)!")
            self.ent_deal_date.focus()
            return

        if not (date(2000, 1, 1) <= parsed_date <= date.today()):
            messagebox.showerror("Помилка дати", f"Дата угоди має бути між 2000-01-01 та {date.today()}!")
            self.ent_deal_date.focus()
            return

        car_id = int(car_val.split(" — ")[0])
        client_id = int(client_val.split(" — ")[0])
        paid = self.var_deal_paid.get()

        # Захист від повторного продажу вже оплаченого авто
        cur = self.conn.cursor()
        cur.execute("SELECT id FROM Угоди_купівлі WHERE авто_id = ? AND оплачено = 1", (car_id,))
        if cur.fetchone():
            messagebox.showerror("Авто недоступне", "Цей автомобіль уже продано та повністю оплачено за іншою угодою!")
            return

        cur.execute(
            "INSERT INTO Угоди_купівлі (авто_id, клієнт_id, дата_оформлення, оплачено) VALUES (?, ?, ?, ?)",
            (car_id, client_id, deal_date_str, paid)
        )
        self.conn.commit()
        self.load_deals()
        messagebox.showinfo("Готово", "Угоду успішно оформлено!")

    def delete_deal(self):
        selected = self.tree_deals.selection()
        if not selected:
            messagebox.showwarning("Увага", "Вибери угоду у таблиці!")
            return

        values = self.tree_deals.item(selected[0])["values"]
        if not messagebox.askyesno("Підтвердження", f"Видалити угоду №{values[0]} ({values[1]} — {values[4]})?"):
            return

        cur = self.conn.cursor()
        cur.execute("DELETE FROM Угоди_купівлі WHERE id = ?", (values[0],))
        self.conn.commit()
        self.load_deals()


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoMatchApp(root)
    root.mainloop()