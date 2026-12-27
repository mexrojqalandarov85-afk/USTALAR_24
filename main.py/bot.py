# ==========================================================
# USTALAR 24 — TELEGRAM BOT
# Python 3.10+ | Aiogram 3 | SQLite
# ==========================================================

# 1. KUTUBXONALAR
import asyncio
import logging
import sqlite3

from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage


# ==========================================================
# 2. BOT SOZLAMALARI
# ==========================================================


BOT_TOKEN = "9179847071:AAGDuMg9LbHWiVwuhz7u_kdBu0FpAkvuBOU"

ADMIN_IDS = [
    7882848600  # O'zingizning Telegram ID raqamingiz
]

COMMISSION = 15
REGION = "Toshkent"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# ==========================================================
# 3. MA'LUMOTLAR BAZASI
# ==========================================================

db = sqlite3.connect("ustalar24.db")
db.row_factory = sqlite3.Row

db.execute("PRAGMA journal_mode=WAL")
db.execute("PRAGMA busy_timeout=30000")


# ==========================================================
# 4. JADVALLARNI YARATISH
# ==========================================================

db.executescript("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    full_name TEXT,
    phone TEXT,
    role TEXT DEFAULT 'client',
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS masters (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    phone TEXT,
    category TEXT,
    experience TEXT,
    status TEXT DEFAULT 'pending',
    balance REAL DEFAULT 0,
    total_orders INTEGER DEFAULT 0,
    rating REAL DEFAULT 5
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER,
    master_id INTEGER DEFAULT NULL,
    category TEXT,
    description TEXT,
    address TEXT,
    phone TEXT,
    price REAL DEFAULT 0,
    commission REAL DEFAULT 0,
    status TEXT DEFAULT 'new',
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    client_id INTEGER,
    master_id INTEGER,
    rating INTEGER,
    comment TEXT
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    master_id INTEGER,
    order_id INTEGER,
    amount REAL,
    commission REAL,
    created_at TEXT
);
""")

db.commit()


# ==========================================================
# 5. YORDAMCHI FUNKSIYALAR
# ==========================================================

def execute(query, params=()):
    cur = db.execute(query, params)
    db.commit()
    return cur


def get_user(user_id):
    return db.execute(
        "SELECT * FROM users WHERE user_id=?",
        (user_id,)
    ).fetchone()


def get_master(user_id):
    return db.execute(
        "SELECT * FROM masters WHERE user_id=?",
        (user_id,)
    ).fetchone()


def is_admin(user_id):
    return user_id in ADMIN_IDS


def money(value):
    return f"{value:,.0f} so'm"


# ==========================================================
# 6. KATEGORIYALAR
# ==========================================================

CATEGORIES = [
    "🔌 Elektrik",
    "🚰 Santexnik",
    "🧱 Qurilish ustasi",
    "🎨 Malyar",
    "🪚 Duradgor",
    "❄️ Konditsioner ustasi",
    "🔧 Maishiy texnika",
    "🚪 Eshik va deraza",
    "🧹 Tozalash xizmati",
    "📦 Boshqa xizmat"
]


# ==========================================================
# 7. ASOSIY TUGMALAR
# ==========================================================

def main_keyboard(user_id):
    buttons = [
        [KeyboardButton(text="🛠 Usta xizmatlari"),
         KeyboardButton(text="👨‍🔧 Usta bo'lish")],
        [KeyboardButton(text="📋 Buyurtmalarim"),
         KeyboardButton(text="👤 Profil")],
        [KeyboardButton(text="📞 Yordam")]
    ]

    if is_admin(user_id):
        buttons.append([KeyboardButton(text="⚙️ Admin panel")])

    return ReplyKeyboardMarkup(
        keyboard=buttons,
        resize_keyboard=True
    )


def category_keyboard():
    buttons = [
        [InlineKeyboardButton(
            text=cat,
            callback_data=f"cat:{i}"
        )]
        for i, cat in enumerate(CATEGORIES)
    ]

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ==========================================================
# 8. HOLATLAR
# ==========================================================

class RegisterMaster(StatesGroup):
    name = State()
    phone = State()
    category = State()
    experience = State()


class CreateOrder(StatesGroup):
    description = State()
    address = State()
    phone = State()


class FinishOrder(StatesGroup):
    price = State()


class ReviewOrder(StatesGroup):
    rating = State()
    comment = State()


# ==========================================================
# 9. START VA RO'YXATDAN O'TISH
# ==========================================================

@dp.message(CommandStart())
async def start(message: Message):
    user_id = message.from_user.id

    user = get_user(user_id)

    if not user:
        execute("""
            INSERT INTO users
            (user_id, full_name, created_at)
            VALUES (?, ?, ?)
        """, (
            user_id,
            message.from_user.full_name,
            datetime.now().isoformat()
        ))

    await message.answer(
        "👋 USTALAR 24 botiga xush kelibsiz!\n\n"
        "🏠 Toshkent bo'ylab ishonchli ustalar xizmati.\n\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=main_keyboard(user_id)
    )


# ==========================================================
# 10. USTA BO'LISH
# ==========================================================

@dp.message(F.text == "👨‍🔧 Usta bo'lish")
async def master_register(message: Message, state: FSMContext):
    user_id = message.from_user.id

    master = get_master(user_id)

    if master:
        await message.answer(
            "Sizning arizangiz mavjud.\n"
            f"Holati: {master['status']}"
        )
        return

    await state.set_state(RegisterMaster.name)

    await message.answer(
        "👨‍🔧 Usta sifatida ro'yxatdan o'tish.\n\n"
        "Ism-familiyangizni yozing:"
    )


@dp.message(RegisterMaster.name)
async def master_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(RegisterMaster.phone)

    await message.answer(
        "📞 Telefon raqamingizni yuboring:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[
                KeyboardButton(
                    text="📱 Raqamni yuborish",
                    request_contact=True
                )
            ]],
            resize_keyboard=True
        )
    )


@dp.message(RegisterMaster.phone)
async def master_phone(message: Message, state: FSMContext):
    phone = (
        message.contact.phone_number
        if message.contact
        else message.text.strip()
    )

    await state.update_data(phone=phone)
    await state.set_state(RegisterMaster.category)

    await message.answer(
        "Qaysi xizmat bo'yicha ishlaysiz?",
        reply_markup=ReplyKeyboardRemove()
    )
    await message.answer(
        "Kategoriya tanlang:",
        reply_markup=category_keyboard()
    )


@dp.callback_query(F.data.startswith("mastercat:"))
async def unused_master_category(callback: CallbackQuery):
    await callback.answer()


@dp.callback_query(
    F.data.startswith("cat:"),
    RegisterMaster.category
)
async def master_category(callback: CallbackQuery, state: FSMContext):
    index = int(callback.data.split(":")[1])

    await state.update_data(category=CATEGORIES[index])
    await state.set_state(RegisterMaster.experience)

    await callback.message.answer(
        "Necha yillik tajribangiz bor?"
    )
    await callback.answer()


@dp.message(RegisterMaster.experience)
async def master_experience(message: Message, state: FSMContext):
    data = await state.get_data()

    execute("""
        INSERT INTO masters
        (user_id, name, phone, category, experience, status)
        VALUES (?, ?, ?, ?, ?, 'pending')
    """, (
        message.from_user.id,
        data["name"],
        data["phone"],
        data["category"],
        message.text
    ))

    execute(
        "UPDATE users SET role='master' WHERE user_id=?",
        (message.from_user.id,)
    )

    await state.clear()

    await message.answer(
        "✅ Arizangiz adminga yuborildi.\n"
        "Admin tasdiqlagandan keyin buyurtmalar olishingiz mumkin.",
        reply_markup=main_keyboard(message.from_user.id)
    )

    for admin_id in ADMIN_IDS:
        try:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✅ Tasdiqlash",
                        callback_data=f"approve:{message.from_user.id}"
                    ),
                    InlineKeyboardButton(
                        text="❌ Rad etish",
                        callback_data=f"reject:{message.from_user.id}"
                    )
                ]
            ])

            await bot.send_message(
                admin_id,
                "🆕 YANGI USTA ARIZASI\n\n"
                f"Ism: {data['name']}\n"
                f"Telefon: {data['phone']}\n"
                f"Xizmat: {data['category']}\n"
                f"Tajriba: {message.text}\n"
                f"ID: {message.from_user.id}",
                reply_markup=keyboard
            )
        except Exception as e:
            logging.error(e)


# ==========================================================
# 11. ADMIN USTANI TASDIQLASH
# ==========================================================

@dp.callback_query(F.data.startswith("approve:"))
async def approve_master(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Ruxsat yo'q!", show_alert=True)
        return

    user_id = int(callback.data.split(":")[1])

    execute("""
        UPDATE masters SET status='approved'
        WHERE user_id=?
    """, (user_id,))

    await callback.message.edit_text(
        "✅ Usta tasdiqlandi."
    )

    await bot.send_message(
        user_id,
        "🎉 Tabriklaymiz! Sizning arizangiz tasdiqlandi.\n"
        "Endi buyurtmalar qabul qilishingiz mumkin.",
        reply_markup=main_keyboard(user_id)
    )

    await callback.answer("Tasdiqlandi!")


@dp.callback_query(F.data.startswith("reject:"))
async def reject_master(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Ruxsat yo'q!", show_alert=True)
        return

    user_id = int(callback.data.split(":")[1])

    execute(
        "UPDATE masters SET status='rejected' WHERE user_id=?",
        (user_id,)
    )

    await callback.message.edit_text("❌ Ariza rad etildi.")

    await bot.send_message(
        user_id,
        "Arizangiz admin tomonidan rad etildi."
    )

    await callback.answer("Rad etildi!")


# ==========================================================
# 12. MIJOZ XIZMAT TANLASHI
# ==========================================================

@dp.message(F.text == "🛠 Usta xizmatlari")
async def services(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "🛠 Qanday xizmat kerak?\n"
        "Kerakli kategoriyani tanlang:",
        reply_markup=category_keyboard()
    )


@dp.callback_query(F.data.startswith("cat:"))
async def create_order_category(
    callback: CallbackQuery,
    state: FSMContext
):
    index = int(callback.data.split(":")[1])

    if index >= len(CATEGORIES):
        await callback.answer("Noto'g'ri kategoriya!")
        return

    await state.update_data(category=CATEGORIES[index])
    await state.set_state(CreateOrder.description)

    await callback.message.answer(
        "📝 Muammoni batafsil yozing.\n\n"
        "Masalan: Oshxonadagi kran suv oqizyapti."
    )

    await callback.answer()


# ==========================================================
# 13. BUYURTMA YARATISH
# ==========================================================

@dp.message(CreateOrder.description)
async def order_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(CreateOrder.address)

    await message.answer(
        "📍 Manzilingizni yozing.\n"
        "Masalan: Toshkent, Chilonzor tumani, 12-mavze."
    )


@dp.message(CreateOrder.address)
async def order_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text)
    await state.set_state(CreateOrder.phone)

    await message.answer(
        "📞 Telefon raqamingizni yuboring:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[
                KeyboardButton(
                    text="📱 Telefon raqamni yuborish",
                    request_contact=True
                )
            ]],
            resize_keyboard=True
        )
    )


@dp.message(CreateOrder.phone)
async def order_phone(message: Message, state: FSMContext):
    phone = (
        message.contact.phone_number
        if message.contact
        else message.text.strip()
    )

    data = await state.get_data()

    cur = execute("""
        INSERT INTO orders
        (client_id, category, description, address,
         phone, status, created_at)
        VALUES (?, ?, ?, ?, ?, 'new', ?)
    """, (
        message.from_user.id,
        data["category"],
        data["description"],
        data["address"],
        phone,
        datetime.now().isoformat()
    ))

    order_id = cur.lastrowid

    await state.clear()

    await message.answer(
        f"✅ BUYURTMA YARATILDI!\n\n"
        f"🆔 Buyurtma: #{order_id}\n"
        f"🛠 Xizmat: {data['category']}\n"
        f"📝 Muammo: {data['description']}\n"
        f"📍 Manzil: {data['address']}\n\n"
        "Mos ustalarga buyurtmangiz yuborilmoqda.",
        reply_markup=main_keyboard(message.from_user.id)
    )

    masters = db.execute("""
        SELECT user_id FROM masters
        WHERE category=? AND status='approved'
    """, (data["category"],)).fetchall()

    if not masters:
        await message.answer(
            "⚠️ Hozircha bu xizmat bo'yicha faol usta topilmadi."
        )
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Buyurtmani qabul qilish",
            callback_data=f"accept:{order_id}"
        )
    ]])

    sent = 0

    for master in masters:
        try:
            await bot.send_message(
                master["user_id"],
                f"🆕 YANGI BUYURTMA!\n\n"
                f"🆔 #{order_id}\n"
                f"🛠 Xizmat: {data['category']}\n"
                f"📝 Muammo: {data['description']}\n"
                f"📍 Manzil: {data['address']}\n"
                f"📞 Telefon: {phone}\n\n"
                "Buyurtmani olish uchun tugmani bosing.",
                reply_markup=keyboard
            )
            sent += 1
        except Exception as e:
            logging.error(
                f"Ustaga xabar yuborilmadi: {e}"
            )

    await message.answer(
        f"📨 Buyurtma {sent} ta ustaga yuborildi."
    )


# ==========================================================
# 14. USTA BUYURTMANI QABUL QILISHI
# ==========================================================

@dp.callback_query(F.data.startswith("accept:"))
async def accept_order(callback: CallbackQuery):
    user_id = callback.from_user.id

    master = get_master(user_id)

    if not master or master["status"] != "approved":
        await callback.answer(
            "Siz tasdiqlangan usta emassiz!",
            show_alert=True
        )
        return

    order_id = int(callback.data.split(":")[1])

    # Bir vaqtning o'zida faqat bitta usta qabul qilishi mumkin.
    cur = db.execute("""
        UPDATE orders
        SET master_id=?, status='accepted'
        WHERE id=? AND status='new' AND master_id IS NULL
    """, (user_id, order_id))

    db.commit()

    if cur.rowcount == 0:
        await callback.answer(
            "Bu buyurtmani boshqa usta olgan yoki bekor qilingan!",
            show_alert=True
        )
        return

    order = db.execute(
        "SELECT * FROM orders WHERE id=?",
        (order_id,)
    ).fetchone()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        f"🎉 Siz #{order_id} buyurtmani qabul qildingiz!"
    )

    await bot.send_message(
        order["client_id"],
        f"🎉 Buyurtmangizni usta qabul qildi!\n\n"
        f"👨‍🔧 Usta: {master['name']}\n"
        f"📞 Telefon: {master['phone']}\n"
        f"🛠 Xizmat: {order['category']}\n"
        f"🆔 Buyurtma: #{order_id}"
    )

    await callback.answer("Buyurtma sizga biriktirildi!")


# ==========================================================
# 15. USTA BUYURTMALARI
# ==========================================================

@dp.message(F.text == "📋 Buyurtmalarim")
async def my_orders(message: Message):
    user_id = message.from_user.id

    orders = db.execute("""
        SELECT * FROM orders
        WHERE client_id=? OR master_id=?
        ORDER BY id DESC LIMIT 20
    """, (user_id, user_id)).fetchall()

    if not orders:
        await message.answer("Hozircha buyurtmalar mavjud emas.")
        return

    for order in orders:
        await message.answer(
            f"🆔 Buyurtma: #{order['id']}\n"
            f"🛠 Xizmat: {order['category']}\n"
            f"📍 Manzil: {order['address']}\n"
            f"💰 Narx: {money(order['price'])}\n"
            f"📌 Holat: {order['status']}"
        )


# ==========================================================
# 16. BUYURTMANI BAJARISH
# ==========================================================

@dp.message(F.text == "🏁 Buyurtmani yakunlash")
async def finish_help(message: Message, state: FSMContext):
    master = get_master(message.from_user.id)

    if not master or master["status"] != "approved":
        await message.answer("Faqat tasdiqlangan ustalar foydalanadi.")
        return

    orders = db.execute("""
        SELECT id FROM orders
        WHERE master_id=? AND status='accepted'
    """, (message.from_user.id,)).fetchall()

    if not orders:
        await message.answer("Yakunlash uchun faol buyurtma yo'q.")
        return

    buttons = [[
        InlineKeyboardButton(
            text=f"🏁 #{order['id']}",
            callback_data=f"finish:{order['id']}"
        )
    ] for order in orders]

    await message.answer(
        "Qaysi buyurtmani yakunlaysiz?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@dp.callback_query(F.data.startswith("finish:"))
async def finish_start(callback: CallbackQuery, state: FSMContext):
    order_id = int(callback.data.split(":")[1])

    order = db.execute("""
        SELECT * FROM orders
        WHERE id=? AND master_id=? AND status='accepted'
    """, (order_id, callback.from_user.id)).fetchone()

    if not order:
        await callback.answer("Buyurtma topilmadi!", show_alert=True)
        return

    await state.update_data(order_id=order_id)
    await state.set_state(FinishOrder.price)

    await callback.message.answer(
        f"#{order_id} buyurtma uchun yakuniy narxni so'mda yozing."
    )

    await callback.answer()


@dp.message(FinishOrder.price)
async def finish_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.replace(" ", "").replace(",", "."))
        if price <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Narxni to'g'ri kiriting.")
        return

    data = await state.get_data()
    order_id = data["order_id"]
    master_id = message.from_user.id

    order = db.execute("""
        SELECT * FROM orders
        WHERE id=? AND master_id=? AND status='accepted'
    """, (order_id, master_id)).fetchone()

    if not order:
        await state.clear()
        await message.answer("Buyurtma holati o'zgargan.")
        return

    commission = price * COMMISSION / 100

    execute("""
        UPDATE orders
        SET price=?, commission=?, status='completed'
        WHERE id=? AND master_id=? AND status='accepted'
    """, (price, commission, order_id, master_id))

    execute("""
        UPDATE masters
        SET balance=balance+?, total_orders=total_orders+1
        WHERE user_id=?
    """, (price - commission, master_id))

    execute("""
        INSERT INTO transactions
        (master_id, order_id, amount, commission, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        master_id,
        order_id,
        price,
        commission,
        datetime.now().isoformat()
    ))

    await state.clear()

    await message.answer(
        f"✅ Buyurtma yakunlandi!\n\n"
        f"💰 Buyurtma narxi: {money(price)}\n"
        f"📊 Komissiya (15%): {money(commission)}\n"
        f"💵 Usta ulushi: {money(price-commission)}"
    )

    await bot.send_message(
        order["client_id"],
        f"🏁 #{order_id} buyurtma bajarildi!\n\n"
        f"💰 Yakuniy narx: {money(price)}\n\n"
        "Xizmat uchun baho berishingiz mumkin."
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=str(i) + " ⭐",
                callback_data=f"rate:{order_id}:{i}"
            )
        ]
        for i in range(1, 6)
    ])

    await bot.send_message(
        order["client_id"],
        "Ustaga baho bering:",
        reply_markup=keyboard
    )


# ==========================================================
# 17. MIJOZ REYTINGI
# ==========================================================

@dp.callback_query(F.data.startswith("rate:"))
async def rate_master(callback: CallbackQuery, state: FSMContext):
    _, order_id, rating = callback.data.split(":")
    order_id = int(order_id)
    rating = int(rating)

    order = db.execute("""
        SELECT * FROM orders
        WHERE id=? AND client_id=? AND status='completed'
    """, (order_id, callback.from_user.id)).fetchone()

    if not order:
        await callback.answer("Reyting berib bo'lmaydi.", show_alert=True)
        return

    existing = db.execute(
        "SELECT id FROM reviews WHERE order_id=?",
        (order_id,)
    ).fetchone()

    if existing:
        await callback.answer("Siz allaqachon baho bergansiz.")
        return

    await state.update_data(
        order_id=order_id,
        rating=rating
    )
    await state.set_state(ReviewOrder.comment)

    await callback.message.answer(
        "✍️ Usta haqida izoh yozing.\n"
        "Agar izoh qoldirmoqchi bo'lmasangiz, /skip yuboring."
    )

    await callback.answer()


@dp.message(ReviewOrder.comment)
async def review_comment(message: Message, state: FSMContext):
    data = await state.get_data()

    order = db.execute(
        "SELECT * FROM orders WHERE id=?",
        (data["order_id"],)
    ).fetchone()

    if not order:
        await state.clear()
        return

    comment = "" if message.text == "/skip" else message.text

    execute("""
        INSERT INTO reviews
        (order_id, client_id, master_id, rating, comment)
        VALUES (?, ?, ?, ?, ?)
    """, (
        data["order_id"],
        message.from_user.id,
        order["master_id"],
        data["rating"],
        comment
    ))

    average = db.execute("""
        SELECT AVG(rating) AS avg_rating
        FROM reviews WHERE master_id=?
    """, (order["master_id"],)).fetchone()["avg_rating"]

    execute("""
        UPDATE masters SET rating=? WHERE user_id=?
    """, (average, order["master_id"]))

    await state.clear()

    await message.answer("⭐ Rahmat! Bahoyingiz qabul qilindi.")


# ==========================================================
# 18. PROFIL
# ==========================================================

@dp.message(F.text == "👤 Profil")
async def profile(message: Message):
    user_id = message.from_user.id

    user = get_user(user_id)
    master = get_master(user_id)

    text = (
        "👤 PROFIL\n\n"
        f"Ism: {user['full_name'] if user else message.from_user.full_name}\n"
        f"ID: {user_id}\n"
    )

    if master:
        text += (
            "\n👨‍🔧 USTA MA'LUMOTLARI\n"
            f"Xizmat: {master['category']}\n"
            f"Holat: {master['status']}\n"
            f"Reyting: {master['rating']:.1f} ⭐\n"
            f"Buyurtmalar: {master['total_orders']}\n"
            f"Hisob: {money(master['balance'])}\n"
        )

    await message.answer(text)


# ==========================================================
# 19. YORDAM
# ==========================================================

@dp.message(F.text == "📞 Yordam")
async def help_center(message: Message):
    await message.answer(
        "📞 USTALAR 24 YORDAM MARKAZI\n\n"
        "Savollaringiz yoki muammolaringiz bo'lsa, "
        "administrator bilan bog'laning."
    )


# ==========================================================
# 20. ADMIN PANEL
# ==========================================================

@dp.message(F.text == "⚙️ Admin panel")
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="👨‍🔧 Ustalar",
                callback_data="admin:masters"
            )
        ],
        [
            InlineKeyboardButton(
                text="📋 Buyurtmalar",
                callback_data="admin:orders"
            )
        ],
        [
            InlineKeyboardButton(
                text="📊 Statistika",
                callback_data="admin:stats"
            )
        ]
    ])

    await message.answer(
        "⚙️ USTALAR 24 ADMIN PANEL",
        reply_markup=keyboard
    )


# ==========================================================
# 21. ADMIN USTALAR RO'YXATI
# ==========================================================

@dp.callback_query(F.data == "admin:masters")
async def admin_masters(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return

    masters = db.execute("""
        SELECT * FROM masters
        ORDER BY user_id DESC LIMIT 30
    """).fetchall()

    if not masters:
        await callback.message.answer("Ustalar mavjud emas.")
        await callback.answer()
        return

    for master in masters:
        await callback.message.answer(
            f"👨‍🔧 {master['name']}\n"
            f"ID: {master['user_id']}\n"
            f"Xizmat: {master['category']}\n"
            f"Telefon: {master['phone']}\n"
            f"Holat: {master['status']}\n"
            f"Reyting: {master['rating']}"
        )

    await callback.answer()


# ==========================================================
# 22. ADMIN BUYURTMALAR
# ==========================================================

@dp.callback_query(F.data == "admin:orders")
async def admin_orders(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return

    orders = db.execute("""
        SELECT * FROM orders ORDER BY id DESC LIMIT 30
    """).fetchall()

    if not orders:
        await callback.message.answer("Buyurtmalar yo'q.")
    else:
        for order in orders:
            await callback.message.answer(
                f"🆔 #{order['id']}\n"
                f"Xizmat: {order['category']}\n"
                f"Mijoz: {order['client_id']}\n"
                f"Usta: {order['master_id']}\n"
                f"Narx: {money(order['price'])}\n"
                f"Holat: {order['status']}"
            )

    await callback.answer()


# ==========================================================
# 23. ADMIN STATISTIKA
# ==========================================================

@dp.callback_query(F.data == "admin:stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return

    users = db.execute(
        "SELECT COUNT(*) AS n FROM users"
    ).fetchone()["n"]

    masters = db.execute(
        "SELECT COUNT(*) AS n FROM masters"
    ).fetchone()["n"]

    orders = db.execute(
        "SELECT COUNT(*) AS n FROM orders"
    ).fetchone()["n"]

    completed = db.execute("""
        SELECT COUNT(*) AS n FROM orders
        WHERE status='completed'
    """).fetchone()["n"]

    commission = db.execute("""
        SELECT COALESCE(SUM(commission), 0) AS total
        FROM orders WHERE status='completed'
    """).fetchone()["total"]

    await callback.message.answer(
        "📊 USTALAR 24 STATISTIKA\n\n"
        f"👥 Foydalanuvchilar: {users}\n"
        f"👨‍🔧 Ustalar: {masters}\n"
        f"📋 Jami buyurtmalar: {orders}\n"
        f"✅ Bajarilgan: {completed}\n"
        f"💰 Hisoblangan komissiya: {money(commission)}"
    )

    await callback.answer()


# ==========================================================
# 24. ADMIN BUYRUQLARI
# ==========================================================

@dp.message(Command("id"))
async def get_id(message: Message):
    await message.answer(
        f"Telegram ID: {message.from_user.id}"
    )


@dp.message(Command("stats"))
async def stats_command(message: Message):
    if not is_admin(message.from_user.id):
        return

    users = db.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    orders = db.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    await message.answer(
        f"Foydalanuvchilar: {users}\n"
        f"Buyurtmalar: {orders}"
    )


# ==========================================================
# 25. BOTNI ISHGA TUSHIRISH
# ==========================================================

async def main():
    print("===================================")
    print("       USTALAR 24 ISHGA TUSHDI")
    print("===================================")

    await bot.delete_webhook(drop_pending_updates=True)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        db.close()un


if __name__ == "__main__":
    asyncio.r(main())
