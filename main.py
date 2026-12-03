
import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.getenv("BOT_TOKEN")

dp = Dispatcher()

MENU = {
    "search": "🔎 Поиск по проблемам",
    "services": "🦷 Каталог услуг",
    "explain": "💬 Объяснения пациентам",
    "questions": "❓ Вопросы пациенту",
    "training": "📚 Обучение и тесты",
}

PROBLEMS = {
    "Болит зуб": "Возможные причины: кариес, пульпит, воспаление тканей вокруг корня. Нужен осмотр стоматолога.",
    "Реакция на холодное": "Возможные причины: чувствительность эмали, кариес, повреждение пломбы. Причину определит врач.",
    "Кровоточат дёсны": "Возможные причины: воспаление дёсен, зубной налёт и камень. Может потребоваться профессиональная гигиена.",
    "Скололся зуб": "Возможные варианты восстановления: пломба, вкладка или коронка. Выбор зависит от объёма повреждения.",
    "Нет зуба": "Возможные варианты восстановления: имплантация, мостовидный или съёмный протез. Нужна консультация врача.",
}

SERVICES = {
    "Профгигиена": "Удаление зубных отложений ультразвуком и налёта AirFlow. Врач подбирает процедуру по состоянию полости рта.",
    "Лечение кариеса": "Удаление поражённых тканей зуба и восстановление пломбой.",
    "Лечение каналов": "Эндодонтическое лечение при воспалении или повреждении пульпы.",
    "Коронка": "Конструкция, которая покрывает зуб и помогает восстановить его форму и функцию.",
    "Виниры": "Тонкие накладки на переднюю поверхность зубов для изменения их внешнего вида.",
    "Имплантация": "Установка импланта для последующего восстановления отсутствующего зуба.",
    "Удаление зуба": "Удаление зуба по показаниям после осмотра и диагностики.",
    "Съёмный протез": "Съёмная конструкция для восстановления отсутствующих зубов.",
}

SCRIPTS = {
    "Профгигиена": "Профессиональная гигиена помогает убрать налёт и зубной камень в труднодоступных местах. Врач подберёт подходящий способ очистки после осмотра.",
    "Коронка": "Коронка помогает восстановить сильно разрушенный зуб, закрывая его со всех сторон. Материал и конструкцию выбирает врач с учётом клинической ситуации.",
    "Имплантация": "Имплант — это искусственная опора, которую устанавливают в кость для восстановления отсутствующего зуба. Возможность и сроки лечения определяет врач после диагностики.",
    "Лечение кариеса": "При лечении кариеса врач удаляет повреждённые ткани и восстанавливает зуб пломбировочным материалом.",
}

QUESTIONS = (
    "Чтобы лучше понять потребность пациента, можно спросить:\n\n"
    "1. Что именно вас беспокоит?\n"
    "2. Как давно появилась проблема?\n"
    "3. Есть ли боль или чувствительность?\n"
    "4. Обращались ли вы уже к стоматологу?\n"
    "5. Что для вас сейчас важнее всего при выборе лечения?"
)

def menu_keyboard():
    kb = InlineKeyboardBuilder()
    for key, title in MENU.items():
        kb.button(text=title, callback_data=key)
    kb.adjust(1)
    return kb.as_markup()

def list_keyboard(items, prefix):
    kb = InlineKeyboardBuilder()
    for name in items:
        kb.button(text=name, callback_data=f"{prefix}:{name}")
    kb.button(text="⬅️ Главное меню", callback_data="home")
    kb.adjust(1)
    return kb.as_markup()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я DentalHelper 🦷\n\n"
        "Помогу разобраться в стоматологических услугах "
        "и подготовить понятное объяснение для пациента.\n\n"
        "Выбери нужный раздел:",
        reply_markup=menu_keyboard()
    )

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    await call.message.edit_text(
        "Главное меню DentalHelper 🦷",
        reply_markup=menu_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data == "search")
async def search(call: CallbackQuery):
    await call.message.edit_text(
        "Выбери проблему:",
        reply_markup=list_keyboard(PROBLEMS, "problem")
    )
    await call.answer()

@dp.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    await call.message.edit_text(
        "Каталог стоматологических услуг:",
        reply_markup=list_keyboard(SERVICES, "service")
    )
    await call.answer()

@dp.callback_query(F.data == "explain")
async def explain(call: CallbackQuery):
    await call.message.edit_text(
        "Выбери тему для объяснения пациенту:",
        reply_markup=list_keyboard(SCRIPTS, "script")
    )
    await call.answer()

@dp.callback_query(F.data == "questions")
async def questions(call: CallbackQuery):
    await call.message.edit_text(
        QUESTIONS,
        reply_markup=list_keyboard(["Назад"], "back")
    )
    await call.answer()

@dp.callback_query(F.data == "training")
async def training(call: CallbackQuery):
    await call.message.edit_text(
        "📚 Мини-тест\n\n"
        "Что помогает выявить причину боли в зубе?\n\n"
        "A. Только рассказ пациента\n"
        "B. Осмотр и диагностика стоматолога\n"
        "C. Самостоятельный выбор лечения",
        reply_markup=list_keyboard(
            ["A", "B", "C"], "answer"
        )
    )
    await call.answer()

@dp.callback_query(F.data.startswith("problem:"))
async def show_problem(call: CallbackQuery):
    name = call.data.split(":", 1)[1]
    await call.message.edit_text(
        f"🔎 {name}\n\n{PROBLEMS[name]}\n\n"
        "Это справочная информация, не диагноз.",
        reply_markup=menu_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data.startswith("service:"))
async def show_service(call: CallbackQuery):
    name = call.data.split(":", 1)[1]
    await call.message.edit_text(
        f"🦷 {name}\n\n{SERVICES[name]}",
        reply_markup=menu_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data.startswith("script:"))
async def show_script(call: CallbackQuery):
    name = call.data.split(":", 1)[1]
    await call.message.edit_text(
        f"💬 Объяснение пациенту: {name}\n\n{SCRIPTS[name]}",
        reply_markup=menu_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data.startswith("answer:"))
async def answer(call: CallbackQuery):
    choice = call.data.split(":", 1)[1]
    result = "Верно! Осмотр и диагностика помогают врачу определить причину." if choice == "B" else "Не совсем. Правильный ответ — B."
    await call.message.edit_text(
        result,
        reply_markup=menu_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data.startswith("back:"))
async def back(call: CallbackQuery):
    await call.message.edit_text(
        "Главное меню DentalHelper 🦷",
        reply_markup=menu_keyboard()
    )
    await call.answer()

async def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN")
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
