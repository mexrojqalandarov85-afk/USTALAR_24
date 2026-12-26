        return
    rows = db.execute("""
        SELECT full_name, role, phone, user_id FROM users ORDER BY created_at DESC LIMIT 20
    """).fetchall()
    if not rows:
        await message.answer("Foydalanuvchilar yo'q.")
        return
    text = "<b>👥 OXIRGI FOYDALANUVCHILAR</b>\n\n"
    for row in rows:
        text += f"{row['full_name']} | {row['role']}\n{row['phone']} | ID: {row['user_id']}\n\n"
    await message.answer(text)

# 20. YORDAM
@dp.message(F.text == "☎️ Yordam")
async def help_handler(message: Message):
    await message.answer(
        "☎️ <b>USTALAR 24 YORDAM MARKAZI</b>\n\n"
        "Muammo yoki savolingizni adminga yuboring.\n"
        "Admin ID sozlamalarda ko'rsatilgan bo'lishi kerak."
    )

# 21. BEGONA XABARLAR VA BEKOR QILISH
@dp.message(F.text == "❌ Bekor qilish")
async def cancel_any(message: Message, state: FSMContext):
    await state.clear()
    user = get_user(message.from_user.id)
    role = user["role"] if user else "client"
    await message.answer("Amal bekor qilindi.", reply_markup=main_menu(role))

@dp.message()
async def fallback(message: Message):
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Botdan foydalanish uchun /start buyrug'ini bosing.")
        return
    role = "admin" if message.from_user.id == ADMIN_ID and ADMIN_ID else user["role"]
    await message.answer("Menyudagi kerakli tugmani tanlang.", reply_markup=main_menu(role))

# 22. BOTNI ISHGA TUSHIRISH
async def main():
    init_db()
    logging.info("USTALAR 24 ishga tushmoqda...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        db.close()
