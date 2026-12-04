import asyncio
import os
import re
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.dispatcher.middlewares.base import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.getenv("BOT_TOKEN")
dp = Dispatcher(storage=MemoryStorage())
OWNER_ID = int(os.getenv("OWNER_ID", "742539969") or 742539969)
# Access is managed in SQLite: owner, manager, supervisor.

# Справочник. Диагноз и план лечения определяет стоматолог после осмотра.
MENU = [
    ("search", "🔎 Поиск по проблемам"), ("services", "🦷 Каталог услуг"),
    ("explain", "💬 Объяснить пациенту"), ("sales", "💰 Продажи и возражения"),
    ("questions", "❓ Вопросы пациенту"), ("salesflow", "🧭 Продажа: от обращения до записи"),
    ("training", "📚 Обучение и тесты"), ("clients", "👥 Мой журнал клиентов"), ("favorites", "⭐ Избранное"),
    ("quick", "⚡ Быстрые ответы"), ("recent", "🕘 Недавно просмотренное"),
    ("today", "📅 На сегодня"), ("help", "ℹ️ Как пользоваться")
]

PROBLEMS = {
"Болит зуб": ("Кариес, воспаление пульпы, трещина или воспаление тканей около корня. Причину устанавливает врач.",
"Консультация стоматолога-терапевта; по показаниям лечение кариеса или каналов.",
"Где болит? Постоянно или от холодного/горячего? Как давно? Есть ли отёк?",
"Причины зубной боли бывают разными. Врач осмотрит зуб и при необходимости проведёт диагностику, после чего объяснит варианты лечения."),
"Реакция на холодное или горячее": ("Чувствительность, кариес, оголение корня, трещина или проблема с пломбой.",
"Осмотр стоматолога; лечение зависит от причины.",
"Боль быстро проходит или сохраняется? Реакция только на холодное или также на горячее и сладкое?",
"Чувствительность — это симптом, а не диагноз. Врач проверит зубы, дёсны и пломбы, чтобы определить причину."),
"Больно при накусывании": ("Воспаление тканей около корня, трещина, высокая пломба или другие причины.",
"Осмотр и диагностика у стоматолога.",
"Больно на одном зубе? Появилось после лечения или само по себе?",
"Боль при накусывании важно проверить очно. Врач определит, связано ли это с зубом, пломбой или окружающими тканями."),
"Кровоточат дёсны": ("Часто связана с воспалением дёсен и зубным налётом; возможны и другие причины.",
"Осмотр дёсен, оценка необходимости профгигиены и лечения у пародонтолога.",
"Кровит при чистке или само по себе? Есть отёк, запах или подвижность зубов?",
"Кровоточивость часто появляется при воспалении дёсен. Врач оценит их состояние и подберёт уход и лечение."),
"Неприятный запах изо рта": ("Налёт на языке, воспаление дёсен, кариес, сухость во рту и не только стоматологические причины.",
"Осмотр полости рта; при необходимости гигиена и лечение выявленных проблем.",
"Как давно заметили запах? Есть сухость, кровоточивость или налёт на языке?",
"Причина запаха не всегда связана только с зубами. Стоматолог проверит полость рта и подскажет, с чего начать."),
"Скололся или сломался зуб": ("Травма, кариес, большая пломба, перегрузка или трещина.",
"Осмотр; возможны реставрация, вкладка или коронка.",
"Когда произошёл скол? Есть боль или чувствительность? Сохранился фрагмент?",
"Способ восстановления зависит от объёма повреждения. Врач оценит оставшиеся ткани и предложит варианты."),
"Потемнел зуб": ("Изменение цвета эмали, старые материалы, травма или изменения внутри зуба.",
"Диагностика у стоматолога; затем обсуждение лечения или эстетической коррекции.",
"Потемнел один зуб или несколько? Резко или постепенно? Были травмы?",
"Сначала важно понять причину изменения цвета. После осмотра врач объяснит возможные способы коррекции."),
"Нет одного или нескольких зубов": ("Зуб отсутствует после удаления, травмы или был утрачен ранее.",
"Консультация ортопеда и при необходимости имплантолога. Возможны имплант, мост или съёмный протез.",
"Как давно нет зуба? Какой именно? Важнее жевание, внешний вид или оба аспекта?",
"Есть несколько способов восстановить зуб. Врач оценит прикус, соседние зубы и кость, затем сравнит варианты."),
"Шатается зуб": ("Воспаление пародонта, травма, перегрузка или другие состояния.",
"Осмотр стоматолога, при необходимости пародонтолога.",
"Шатается один зуб или несколько? Есть кровоточивость, боль, отёк или травма?",
"Подвижность зуба требует осмотра. Врач оценит причину и возможные способы сохранить зуб."),
"Зуб мудрости беспокоит": ("Затруднённое прорезывание, воспаление десны, кариес или неправильное положение.",
"Консультация хирурга-стоматолога и диагностика; удаление только по показаниям.",
"Есть отёк, боль при открывании рта, неприятный вкус или температура?",
"Не каждый зуб мудрости нужно удалять. Хирург оценит его положение и объяснит варианты."),
}

SERVICES = {
"Профессиональная гигиена": ("Удаление мягкого и твёрдого налёта и полировка. Методы подбираются по состоянию зубов и дёсен.",
"Для удаления отложений и поддержания здоровья полости рта; частоту определяет специалист.",
"Осмотр, удаление отложений подходящими инструментами, полировка и рекомендации. Могут применяться ультразвук и AirFlow.",
"Помогает уменьшить налёт и отложения и облегчить домашнюю гигиену.",
"Возможны временная чувствительность и дискомфорт. Не заменяет лечение кариеса и заболеваний дёсен.",
"Когда вы последний раз проходили гигиену? Есть кровоточивость или чувствительность?"),
"Лечение кариеса": ("Удаление поражённых тканей и восстановление зуба пломбировочным материалом.",
"Когда врач диагностировал кариозное поражение.",
"Осмотр, при необходимости диагностика и обезболивание, удаление поражённых тканей и восстановление зуба.",
"Помогает восстановить повреждённую часть зуба и его функцию.",
"Объём лечения зависит от глубины поражения и состояния зуба.",
"Есть боль или чувствительность? Когда заметили проблему? Лечили ли этот зуб раньше?"),
"Лечение корневых каналов": ("Обработка системы корневых каналов и их заполнение по показаниям.",
"При заболеваниях или повреждениях пульпы и тканей около корня.",
"Диагностика, обезболивание по показаниям, обработка и заполнение каналов, восстановление зуба.",
"Может позволить сохранить зуб, который иначе мог бы потребовать удаления.",
"Результат зависит от анатомии каналов и состояния зуба; может потребоваться коронка.",
"Была сильная или ночная боль? Есть снимок? Лечили зуб раньше?"),
"Реставрация зуба": ("Восстановление формы, цвета и функции зуба композитным материалом.",
"При сколах и дефектах, если состояние зуба позволяет такой вариант.",
"Подбор оттенка, подготовка поверхности и восстановление формы материалом.",
"В ряде случаев позволяет восстановить зуб без лабораторной конструкции.",
"Возможности зависят от размера дефекта и нагрузки; материал может окрашиваться или скалываться.",
"Что беспокоит больше — внешний вид, форма или функция?"),
"Коронка": ("Несъёмная конструкция, покрывающая видимую часть зуба.",
"При значительном разрушении и других показаниях, которые определяет врач.",
"Подготовка зуба, сканирование или слепок, изготовление, примерка и фиксация.",
"Может защитить ослабленные ткани и восстановить жевательную функцию.",
"Требует подготовки зуба; прогноз зависит от ситуации и ухода.",
"Зуб уже лечили? Есть большая пломба или скол? Важнее эстетика или прочность?"),
"Коронка из диоксида циркония": ("Коронка на основе диоксида циркония.",
"Когда врач считает этот материал подходящим для конкретного зуба и прикуса.",
"Планирование, подготовка зуба, сканирование или слепок, изготовление и фиксация.",
"Материал обладает высокой прочностью; эстетика зависит от типа конструкции.",
"Не универсально лучший материал для всех случаев; выбор зависит от прикуса и клинической ситуации.",
"На какой зуб нужна коронка? Что важнее — эстетика, прочность или бюджет?"),
"Виниры": ("Тонкие накладки на переднюю поверхность зубов для изменения внешнего вида.",
"При определённых эстетических задачах после оценки здоровья зубов и прикуса.",
"Планирование улыбки, подготовка по показаниям, слепок или сканирование, изготовление и фиксация.",
"Могут изменить форму, оттенок и визуальные пропорции зубов.",
"Подходят не всем; подготовка эмали может быть необратимой.",
"Что хотите изменить — цвет, форму, промежутки или положение зубов?"),
"Вкладка E-max": ("Керамическая вкладка или накладка для восстановления части зуба.",
"При определённых дефектах, когда пломба не оптимальна, а коронка может быть избыточной.",
"Подготовка зуба, сканирование или слепок, изготовление и фиксация.",
"Позволяет восстановить анатомическую форму и контактные поверхности.",
"Показания зависят от объёма сохранившихся тканей и прикуса.",
"Зуб ранее лечили? Насколько большая пломба или разрушение?"),
"Удаление зуба": ("Хирургическое удаление зуба, когда сохранить его невозможно или есть другие показания.",
"Решение принимает хирург после осмотра и диагностики.",
"Оценка состояния, обезболивание, удаление и рекомендации по уходу.",
"Устраняет зуб, который по заключению врача необходимо удалить.",
"Возможны послеоперационные боль и отёк; врач объяснит уход и тревожные признаки.",
"Что беспокоит? Есть снимок? Есть ли важные особенности здоровья или реакции на анестезию?"),
"Имплантация": ("Установка импланта в кость как опоры для последующего протезирования.",
"Для восстановления отсутствующего зуба при подходящих условиях.",
"Диагностика и планирование, хирургический этап, заживление и протезирование по плану врача.",
"В ряде случаев позволяет восстановить зуб без опоры на соседние зубы.",
"Не всем подходит сразу; могут потребоваться дополнительные процедуры. Сроки индивидуальны.",
"Как давно отсутствует зуб? Есть КТ? Рассматриваете съёмный или несъёмный вариант?"),
"Костная пластика / НКР": ("Методы увеличения или восстановления объёма кости в области планируемой имплантации.",
"Когда по диагностике объёма кости недостаточно для запланированного лечения.",
"Хирург выбирает метод, материалы и сроки; иногда совмещает процедуру с имплантацией.",
"Может создать условия для дальнейшей установки импланта.",
"Добавляет этап лечения и период заживления; возможность индивидуальна.",
"Есть КТ и заключение имплантолога? Обсуждали дефицит костной ткани?"),
"Синус-лифтинг": ("Процедура увеличения объёма кости в боковом отделе верхней челюсти рядом с гайморовой пазухой.",
"В некоторых случаях, когда для имплантации недостаточно высоты кости.",
"Метод и этапность определяет хирург по КТ и клинической ситуации.",
"Может создать условия для последующей имплантации.",
"Подходит не всем; важно оценить состояние пазухи и общее здоровье.",
"В какой области планируется имплантация? Есть КТ и заключение врача?"),
"Съёмный протез": ("Конструкция для восстановления отсутствующих зубов, которую пациент снимает самостоятельно.",
"При частичной или полной потере зубов, если вариант подходит пациенту.",
"Осмотр, слепки или сканы, изготовление, примерка и коррекция.",
"Восстанавливает отсутствующие зубы; иногда является более доступным вариантом.",
"Требует привыкания и ухода; комфорт зависит от анатомии и конструкции.",
"Сколько зубов отсутствует? Есть старый протез? Что в нём неудобно?"),
"All-on-4 / All-on-6": ("Восстановление полного зубного ряда несъёмной конструкцией с опорой на четыре или шесть имплантов в подходящих случаях.",
"При полной или почти полной потере зубов, если условия позволяют такой план.",
"Диагностика, хирургическое планирование, установка имплантов и протезирование по этапам врача.",
"Может дать несъёмное решение для восстановления зубного ряда.",
"Не гарантирует немедленную постоянную конструкцию всем; важны кость, здоровье, прикус и гигиена.",
"Отсутствуют все зубы или часть? Есть КТ? Что важнее — несъёмная конструкция, сроки или бюджет?")
}

SCRIPTS = {
"Профессиональная гигиена": "Профессиональная гигиена помогает удалить налёт и камень там, где щёткой сложно качественно очистить поверхность. Специалист оценит зубы и дёсны и подберёт подходящий метод.",
"Лечение кариеса": "Кариес — повреждение твёрдых тканей зуба. Если врач подтвердит его наличие, он удалит поражённые ткани и восстановит зуб. Чем раньше провести осмотр, тем больше вариантов сохранения тканей может быть доступно.",
"Лечение каналов": "Внутри зуба находится ткань с нервом и сосудами. Если она воспалена или повреждена, врач может рекомендовать лечение каналов. Цель — устранить источник проблемы и по возможности сохранить зуб.",
"Коронка": "Коронка закрывает зуб и помогает восстановить его форму и жевательную функцию. Материал подбирается с учётом расположения зуба, нагрузки и эстетических пожеланий.",
"Виниры": "Виниры — тонкие накладки на переднюю поверхность зубов. Они могут изменить форму и внешний вид улыбки. Перед решением врач проверит эмаль, дёсны и прикус.",
"Имплантация": "Имплант — опора, которую устанавливают в кость на месте отсутствующего зуба. После заживления на него устанавливают коронку или другую конструкцию. Сначала врач оценивает кость и здоровье пациента.",
"Удаление зуба": "Если зуб невозможно надёжно восстановить или есть другие показания, врач может рекомендовать удаление. Он объяснит причину, этапы и варианты восстановления.",
"Съёмный протез": "Съёмный протез помогает восстановить отсутствующие зубы и жевательную функцию. Его можно самостоятельно снимать для ухода. Конструкцию подбирают индивидуально."
}

SALES = {
"Дорого": ("Не спорить с ощущением цены. Уточнить, с чем пациент сравнивает и что входит в альтернативу.",
"Понимаю, стоимость важна. Давайте уточним, что входит в предложенный план и какие есть альтернативы. Врач объяснит различия по этапам и материалам.",
"Вы сравниваете с другой клиникой или хотите уложиться в определённый бюджет?"),
"Я подумаю": ("Уважать решение и выяснить, какой информации не хватает.",
"Конечно, решение должно быть комфортным. Что хотелось бы уточнить — процедуру, сроки, стоимость или альтернативы?",
"Что поможет вам принять решение спокойно?"),
"Боюсь боли": ("Не обещать полное отсутствие боли. Объяснить обсуждение обезболивания с врачом.",
"Понимаю ваше волнение. Перед лечением врач обсудит обезболивание, уточнит предыдущий опыт и объяснит ход процедуры.",
"Был ли раньше неприятный опыт лечения или больше беспокоит неизвестность?"),
"Нет времени": ("Не давить срочностью. Уточнить удобное время; длительность определяет врач.",
"Понимаю. Можно подобрать удобное время консультации. После осмотра врач объяснит этапы и длительность лечения.",
"Вам удобнее будни, вечер или выходные?"),
"Посоветуюсь": ("Поддержать желание обсудить и предложить понятную информацию.",
"Конечно. Я могу кратко перечислить рекомендации врача, варианты и из чего складывается стоимость, чтобы вам было проще всё обсудить.",
"Что важно объяснить близким — необходимость лечения, стоимость или варианты?"),
"Хочу второе мнение": ("Не критиковать других врачей. Поддержать право пациента сравнить мнения.",
"Это нормально — хотеть разобраться. Вы можете получить снимки и план лечения, чтобы обсудить их с другим специалистом.",
"Какая часть плана вызывает больше всего вопросов?")
}

SALES_FLOW = {
"Первое обращение": ("Цель — установить контакт и понять запрос, а не сразу продавать процедуру.",
"Здравствуйте! Подскажите, пожалуйста, что вас беспокоит или какой результат вы хотели бы получить? Я помогу сориентироваться и подобрать удобный следующий шаг.",
"Что для вас сейчас самое важное: разобраться с проблемой, узнать варианты лечения или подобрать время консультации?"),
"Выявление потребности": ("Слушаем пациента, задаём по одному короткому вопросу, не превращаем разговор в анкету.",
"Правильно понимаю, вас больше всего беспокоит [кратко повторить слова пациента]? Давайте уточню пару деталей, чтобы передать врачу полную информацию.",
"Как давно это беспокоит? Обращались ли уже к врачу? Есть ли снимки или предыдущий план лечения?"),
"Объяснение следующего шага": ("Менеджер не ставит диагноз и не назначает услугу. Его задача — объяснить, зачем нужна консультация.",
"По переписке нельзя надёжно определить причину. На консультации врач осмотрит вас, при необходимости назначит диагностику и объяснит возможные варианты.",
"Хотите, я помогу подобрать удобное время для консультации?"),
"Обсуждение стоимости": ("Не придумывать цену и не обещать итоговую стоимость до оценки врачом. Объяснять только подтверждённые клиникой условия.",
"Стоимость зависит от объёма лечения и выбранного врачом плана. На консультации вам объяснят этапы и стоимость каждого варианта до принятия решения.",
"Вам важно заранее понимать общий бюджет или сначала сравнить возможные варианты?"),
"Запись на консультацию": ("Предложить конкретные доступные слоты из расписания клиники. Не выдумывать свободное время.",
"Могу проверить расписание и предложить доступные варианты. Какой день и время вам удобнее?",
"Вам удобнее в будни или выходные? Утром, днём или вечером?"),
"Если пациент пока не готов": ("Уважать решение, не создавать искусственную срочность и договориться о комфортном следующем контакте только с согласия пациента.",
"Конечно, не торопитесь. Если хотите, я могу отправить краткую информацию о консультации, чтобы вы спокойно всё обдумали.",
"Можно ли связаться с вами позже, или вам удобнее написать нам самостоятельно?")
}

QUESTIONS = [
"Что именно вас беспокоит или что хотели бы изменить?",
"Как давно появилась эта ситуация?",
"Есть ли боль, чувствительность, отёк или кровоточивость?",
"Обращались ли вы уже к стоматологу?",
"Есть ли снимки или предыдущий план лечения?",
"Что важнее: здоровье, эстетика, сроки, комфорт или бюджет?",
"Какие дни и время удобны для консультации?"
]

QUIZ = [
("Кто устанавливает диагноз и выбирает лечение?", ["Администратор", "Стоматолог после осмотра", "Пациент"], 1,
"Диагноз и план лечения определяет врач после осмотра и диагностики."),
("Что делать при жалобе на зубную боль?", ["Сразу назвать процедуру", "Уточнить симптомы и предложить осмотр", "Обещать быстрое выздоровление"], 1,
"Сначала уточняем жалобу и организуем консультацию. Нельзя ставить диагноз по переписке."),
("Как отвечать на «дорого»?", ["Спорить", "Сразу обещать скидку", "Уточнить сомнение и объяснить состав плана"], 2,
"Важно понять причину возражения и спокойно объяснить предложение и альтернативы.")
]

DB_PATH = os.getenv("DB_PATH", "/data/dentalhelper.db")

class ClientForm(StatesGroup):
    name = State()
    phone = State()
    service = State()
    source = State()
    status = State()
    followup = State()
    comment = State()

class ClientNoteForm(StatesGroup):
    note = State()

class StaffForm(StatesGroup):
    user_id = State()
    role = State()

CLIENT_STATUSES = ["Новый", "Связались", "Консультация назначена", "Думает", "Перезвонить", "Записан", "Пришёл", "Отказ"]

def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db_connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            service TEXT DEFAULT '',
            source TEXT DEFAULT '',
            status TEXT DEFAULT 'Новый',
            followup TEXT DEFAULT '',
            comment TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS client_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER NOT NULL,
            kind TEXT NOT NULL,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(user_id, kind, name)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS staff (
            user_id INTEGER PRIMARY KEY,
            role TEXT NOT NULL CHECK(role IN ('manager','supervisor')),
            active INTEGER NOT NULL DEFAULT 1,
            added_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS recent_items (
            user_id INTEGER NOT NULL,
            kind TEXT NOT NULL,
            name TEXT NOT NULL,
            viewed_at TEXT NOT NULL,
            PRIMARY KEY(user_id, kind, name)
        )""")

def db_add_client(user_id, data):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with db_connect() as conn:
        cur = conn.execute("INSERT INTO clients(user_id,name,phone,service,source,status,followup,comment,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (user_id, data.get("name", ""), data.get("phone", ""), data.get("service", ""), data.get("source", ""), data.get("status", "Новый"), data.get("followup", ""), data.get("comment", ""), now, now))
        return cur.lastrowid

def get_role(user_id):
    if OWNER_ID and int(user_id) == OWNER_ID:
        return "owner"
    with db_connect() as conn:
        row = conn.execute("SELECT role FROM staff WHERE user_id=? AND active=1", (int(user_id),)).fetchone()
    return row["role"] if row else None

def has_global_client_access(user_id):
    return get_role(user_id) in {"owner", "supervisor"}

def db_set_staff(user_id, role):
    if role not in {"manager", "supervisor"} or int(user_id) == OWNER_ID:
        return False
    with db_connect() as conn:
        conn.execute("INSERT INTO staff(user_id,role,active,added_at) VALUES(?,?,1,?) ON CONFLICT(user_id) DO UPDATE SET role=excluded.role, active=1",
                     (int(user_id), role, datetime.now().strftime("%Y-%m-%d %H:%M")))
    return True

def db_staff_list():
    with db_connect() as conn:
        return conn.execute("SELECT user_id,role,active,added_at FROM staff ORDER BY active DESC, added_at DESC").fetchall()

def db_staff_disable(user_id):
    if int(user_id) == OWNER_ID:
        return False
    with db_connect() as conn:
        cur = conn.execute("UPDATE staff SET active=0 WHERE user_id=?", (int(user_id),))
        return cur.rowcount > 0

def db_get_client(user_id, client_id, all_access=False):
    with db_connect() as conn:
        if all_access:
            return conn.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
        return conn.execute("SELECT * FROM clients WHERE id=? AND user_id=?", (client_id, user_id)).fetchone()

def db_list_clients(user_id, limit=30, all_access=False):
    with db_connect() as conn:
        if all_access:
            return conn.execute("SELECT * FROM clients ORDER BY CASE WHEN followup='' THEN 1 ELSE 0 END, followup, id DESC LIMIT ?", (limit,)).fetchall()
        return conn.execute("SELECT * FROM clients WHERE user_id=? ORDER BY CASE WHEN followup='' THEN 1 ELSE 0 END, followup, id DESC LIMIT ?", (user_id, limit)).fetchall()

def db_search_clients(user_id, query, all_access=False):
    q = f"%{query}%"
    with db_connect() as conn:
        if all_access:
            return conn.execute("SELECT * FROM clients WHERE name LIKE ? OR phone LIKE ? OR service LIKE ? ORDER BY id DESC LIMIT 20", (q, q, q)).fetchall()
        return conn.execute("SELECT * FROM clients WHERE user_id=? AND (name LIKE ? OR phone LIKE ? OR service LIKE ?) ORDER BY id DESC LIMIT 20", (user_id, q, q, q)).fetchall()

def db_update_client(user_id, client_id, field, value, all_access=False):
    if field not in {"status", "followup"}:
        return
    with db_connect() as conn:
        if all_access:
            conn.execute(f"UPDATE clients SET {field}=?, updated_at=? WHERE id=?", (value, datetime.now().strftime("%Y-%m-%d %H:%M"), client_id))
        else:
            conn.execute(f"UPDATE clients SET {field}=?, updated_at=? WHERE id=? AND user_id=?", (value, datetime.now().strftime("%Y-%m-%d %H:%M"), client_id, user_id))

def db_add_note(user_id, client_id, note, all_access=False):
    with db_connect() as conn:
        if all_access:
            row = conn.execute("SELECT user_id FROM clients WHERE id=?", (client_id,)).fetchone()
        else:
            row = conn.execute("SELECT user_id FROM clients WHERE id=? AND user_id=?", (client_id, user_id)).fetchone()
        if row:
            conn.execute("INSERT INTO client_notes(client_id,user_id,note,created_at) VALUES(?,?,?,?)", (client_id,user_id,note,datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.execute("UPDATE clients SET updated_at=? WHERE id=?", (datetime.now().strftime("%Y-%m-%d %H:%M"), client_id))

def db_notes(user_id, client_id, all_access=False):
    with db_connect() as conn:
        if all_access:
            return conn.execute("SELECT note,created_at FROM client_notes WHERE client_id=? ORDER BY id DESC LIMIT 10", (client_id,)).fetchall()
        return conn.execute("SELECT note,created_at FROM client_notes WHERE client_id=? AND user_id=? ORDER BY id DESC LIMIT 10", (client_id, user_id)).fetchall()

def db_stats(user_id, all_access=False):
    with db_connect() as conn:
        if all_access:
            rows = conn.execute("SELECT status, COUNT(*) AS n FROM clients GROUP BY status").fetchall()
            total = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
            due = conn.execute("SELECT COUNT(*) FROM clients WHERE followup<>'' AND followup<=? AND status NOT IN ('Записан','Пришёл','Отказ')", (datetime.now().strftime("%Y-%m-%d"),)).fetchone()[0]
        else:
            rows = conn.execute("SELECT status, COUNT(*) AS n FROM clients WHERE user_id=? GROUP BY status", (user_id,)).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM clients WHERE user_id=?", (user_id,)).fetchone()[0]
            due = conn.execute("SELECT COUNT(*) FROM clients WHERE user_id=? AND followup<>'' AND followup<=? AND status NOT IN ('Записан','Пришёл','Отказ')", (user_id, datetime.now().strftime("%Y-%m-%d"))).fetchone()[0]
    return total, {r["status"]: r["n"] for r in rows}, due

def db_add_favorite(user_id, kind, name):
    with db_connect() as conn:
        conn.execute("INSERT OR IGNORE INTO favorites(user_id,kind,name,created_at) VALUES(?,?,?,?)",
                     (user_id, kind, name, datetime.now().strftime("%Y-%m-%d %H:%M")))

def db_list_favorites(user_id):
    with db_connect() as conn:
        return conn.execute("SELECT kind,name FROM favorites WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()


def db_add_recent(user_id, kind, name):
    with db_connect() as conn:
        conn.execute("INSERT INTO recent_items(user_id,kind,name,viewed_at) VALUES(?,?,?,?) "
                     "ON CONFLICT(user_id,kind,name) DO UPDATE SET viewed_at=excluded.viewed_at",
                     (int(user_id), kind, name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.execute("DELETE FROM recent_items WHERE user_id=? AND (kind,name) NOT IN "
                     "(SELECT kind,name FROM recent_items WHERE user_id=? ORDER BY viewed_at DESC LIMIT 12)",
                     (int(user_id), int(user_id)))

def db_list_recent(user_id):
    with db_connect() as conn:
        return conn.execute("SELECT kind,name FROM recent_items WHERE user_id=? ORDER BY viewed_at DESC LIMIT 12",
                            (int(user_id),)).fetchall()

def db_today_clients(user_id, all_access=False):
    today = datetime.now().strftime("%Y-%m-%d")
    active_statuses = ("Записан", "Пришёл", "Отказ")
    with db_connect() as conn:
        if all_access:
            return conn.execute("SELECT * FROM clients WHERE followup<>'' AND followup<=? "
                                "AND status NOT IN (?,?,?) ORDER BY followup,id DESC LIMIT 50",
                                (today, *active_statuses)).fetchall()
        return conn.execute("SELECT * FROM clients WHERE user_id=? AND followup<>'' AND followup<=? "
                            "AND status NOT IN (?,?,?) ORDER BY followup,id DESC LIMIT 50",
                            (int(user_id), today, *active_statuses)).fetchall()

def db_delete_client(client_id):
    with db_connect() as conn:
        conn.execute("DELETE FROM client_notes WHERE client_id=?", (int(client_id),))
        cur = conn.execute("DELETE FROM clients WHERE id=?", (int(client_id),))
        return cur.rowcount > 0

async def safe_edit(message, text, reply_markup=None):
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise


class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        if not user or not get_role(user.id):
            if hasattr(event, "answer") and event.__class__.__name__ == "CallbackQuery":
                await event.answer("Доступ не предоставлен. Попроси владельца добавить тебя в DentalHelper.", show_alert=True)
            elif hasattr(event, "answer"):
                await event.answer("🔒 У тебя пока нет доступа к DentalHelper. Попроси владельца добавить твой Telegram ID.")
            return
        return await handler(event, data)

dp.message.outer_middleware(AccessMiddleware())
dp.callback_query.outer_middleware(AccessMiddleware())


def item_catalog(kind):
    return {"problem": PROBLEMS, "service": SERVICES, "script": SCRIPTS,
            "sale": SALES, "salesflow": SALES_FLOW}.get(kind, {})

def item_key(kind, name):
    names = list(item_catalog(kind).keys())
    return str(names.index(name)) if name in names else "-1"

def item_name(kind, key):
    names = list(item_catalog(kind).keys())
    try:
        return names[int(key)]
    except (ValueError, IndexError):
        return None

def keyboard(items, prefix, home=True):
    kb = InlineKeyboardBuilder()
    for item in items:
        callback_value = item_key(prefix, item) if prefix in {"problem", "service", "script", "sale", "salesflow"} else str(item)
        kb.button(text=str(item)[:60], callback_data=f"{prefix}:{callback_value}")
    if home:
        kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    return kb.as_markup()

def main_keyboard(user_id=None):
    kb = InlineKeyboardBuilder()
    for key, label in MENU:
        kb.button(text=label, callback_data=f"menu:{key}")
    if user_id and get_role(user_id) == "owner":
        kb.button(text="⚙️ Управление сотрудниками", callback_data="staff:menu")
    kb.adjust(1)
    return kb.as_markup()

def norm(s):
    return re.sub(r"\s+", " ", s.lower().replace("ё", "е")).strip()

SEARCH_ALIASES = {
    "зубная боль": "болит зуб боль зуба ноет зуб",
    "болит": "боль болит ноет ноющая ноющий",
    "десна": "десны десна гингивит кровоточивость",
    "кровь": "кровоточат кровоточивость кровь",
    "запах": "неприятный запах галитоз",
    "скол": "скололся сломался откололся трещина",
    "сломался": "скол сломался откололся трещина",
    "нет зуба": "отсутствует зуб потерял зуб отсутствуют зубы",
    "выпал": "отсутствует зуб потерял зуб",
    "шатается": "подвижность подвижный зуб",
    "мудрости": "зуб мудрости восьмерка восьмерки",
    "восьмерка": "зуб мудрости восьмерки",
    "чистка": "профессиональная гигиена ультразвук airflow налет",
    "камень": "зубной камень налет гигиена",
    "имплант": "имплантация имплантолог",
    "коронка": "коронки цирконий циркониевая протезирование",
    "боюсь": "страх боль анестезия боюсь боли",
    "дорого": "стоимость цена дорого бюджет",
    "цена": "стоимость дорого бюджет",
    "записаться": "запись консультация прием",
    "запись": "записаться консультация прием",
}

STOP_WORDS = {"и", "а", "но", "в", "на", "по", "с", "у", "за", "для", "что", "как", "это", "мне", "уже", "есть", "ли", "пациент", "проблема", "проблемы"}

def tokens(value):
    return [w for w in re.findall(r"[а-яa-z0-9]+", norm(value)) if len(w) > 2 and w not in STOP_WORDS]

def find(query):
    q = norm(query)
    q_tokens = tokens(q)
    if not q_tokens:
        return []
    expanded = set(q_tokens)
    for word in q_tokens:
        expanded.update(tokens(SEARCH_ALIASES.get(word, "")))
    catalog = []
    for kind, data in (("problem", PROBLEMS), ("service", SERVICES), ("script", SCRIPTS), ("sale", SALES), ("salesflow", SALES_FLOW)):
        for name, details in data.items():
            body = " ".join(details) if isinstance(details, (tuple, list)) else str(details)
            searchable = norm(name + " " + body)
            searchable_tokens = set(tokens(searchable))
            score = 0
            if q in searchable:
                score += 12
            matched = expanded & searchable_tokens
            score += len(matched) * 3
            if name and norm(name) in q:
                score += 8
            # Exact user words in the card title are especially meaningful.
            title_tokens = set(tokens(name))
            score += len(set(q_tokens) & title_tokens) * 4
            if score:
                catalog.append((score, kind, name))
    catalog.sort(key=lambda x: (-x[0], x[1], x[2]))
    return [(kind, name, score) for score, kind, name in catalog[:10]]

def item_text(kind, name):
    if kind == "problem" and name in PROBLEMS:
        causes, service, ask, say = PROBLEMS[name]
        return f"🔎 {name}\n\nВозможные причины:\n{causes}\n\nКуда направить:\n{service}\n\nЧто уточнить:\n{ask}\n\nКак объяснить пациенту:\n{say}"
    if kind == "service" and name in SERVICES:
        what, when, how, benefit, limits, ask = SERVICES[name]
        return f"🦷 {name}\n\nЧто это:\n{what}\n\nКогда применяется:\n{when}\n\nКак проходит:\n{how}\n\nПольза:\n{benefit}\n\nОграничения:\n{limits}\n\nЧто спросить:\n{ask}"
    if kind == "script" and name in SCRIPTS:
        return f"💬 Готовое объяснение пациенту — {name}\n\n{SCRIPTS[name]}"
    if kind == "sale" and name in SALES:
        idea, reply, ask = SALES[name]
        return f"💰 Возражение: {name}\n\nТактика:\n{idea}\n\nПример ответа:\n{reply}\n\nУточняющий вопрос:\n{ask}"
    if kind == "salesflow" and name in SALES_FLOW:
        idea, reply, ask = SALES_FLOW[name]
        return f"🧭 {name}\n\nЗадача этапа:\n{idea}\n\nПример фразы:\n{reply}\n\nЧто уточнить:\n{ask}"
    return "Материал не найден."

async def home(message, user_id=None):
    user_id = user_id or message.from_user.id
    await safe_edit(message, 
        "🦷 DentalHelper\n\nБыстрый справочник для общения с пациентами.\n"
        "Выбери раздел или просто напиши, что нужно найти.\n"
        "Примеры: «болит при накусывании», «коронка», «дорого», «запись на консультацию».\n\n"
        "Быстрые команды: /search — поиск, /today — контакты на сегодня.",
        reply_markup=main_keyboard(user_id))

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🦷 Добро пожаловать в DentalHelper!\n\n"
        "Помогу быстро найти информацию, подготовить объяснение пациенту и разобрать возражения.\n"
        "Выбери раздел или отправь поисковый запрос обычным сообщением.\n\n"
        "Важно: диагноз и план лечения определяет стоматолог после осмотра.",
        reply_markup=main_keyboard(message.from_user.id))

@dp.message(Command("today"))
async def today_command(message: Message):
    rows = db_today_clients(message.from_user.id, all_access=has_global_client_access(message.from_user.id))
    if not rows:
        await message.answer("📅 На сегодня нет запланированных или просроченных контактов.", reply_markup=main_keyboard(message.from_user.id))
        return
    kb = InlineKeyboardBuilder()
    for c in rows:
        kb.button(text=f"{c['followup']} · {c['name']} · {c['status']}"[:60], callback_data=f"crm:view:{c['id']}")
    kb.adjust(1)
    await message.answer(f"📅 Контактов на сегодня и просроченных: {len(rows)}", reply_markup=kb.as_markup())

@dp.message(Command("search"))
async def search_command(message: Message):
    await message.answer("🔎 Напиши, что нужно найти: услугу, симптом, возражение или вопрос пациента.")

@dp.message(Command("cancel"))
async def cancel_form(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=main_keyboard(message.from_user.id))

@dp.message(F.text, StateFilter(None), ~F.text.startswith("/"))
async def text_search(message: Message):
    q = message.text.strip()
    if q.startswith("/"):
        return
    results = find(q)
    if not results:
        await message.answer(
            "Пока не нашёл подходящий материал. Попробуй написать конкретнее: «болит зуб», «кровоточат дёсны», «имплантация», «боюсь боли» или «дорого».",
            reply_markup=main_keyboard(message.from_user.id))
        return

    # Если запрос достаточно конкретный — сразу показываем ответ, без перехода в раздел.
    kind, name, score = results[0]
    second_score = results[1][2] if len(results) > 1 else 0
    if score >= 10 and (score - second_score >= 2 or score >= 18):
        db_add_recent(message.from_user.id, kind, name)
        kb = InlineKeyboardBuilder()
        kb.button(text="⭐ В избранное", callback_data=f"fav:{kind}:{item_key(kind, name)}")
        kb.button(text="🏠 Главное меню", callback_data="home")
        kb.adjust(1)
        await message.answer(item_text(kind, name), reply_markup=kb.as_markup())
        return

    kb = InlineKeyboardBuilder()
    icons = {"problem": "🔎", "service": "🦷", "script": "💬", "sale": "💰", "salesflow": "🧭"}
    for result_kind, result_name, _ in results:
        kb.button(text=f"{icons[result_kind]} {result_name}"[:60], callback_data=f"open:{result_kind}:{item_key(result_kind, result_name)}")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    await message.answer(f"Нашёл несколько подходящих материалов по запросу «{q}». Выбери наиболее подходящий:", reply_markup=kb.as_markup())

@dp.callback_query(F.data == "home")
async def home_cb(call: CallbackQuery):
    await home(call.message, call.from_user.id)
    await call.answer()

@dp.callback_query(F.data.startswith("menu:"))
async def menu(call: CallbackQuery):
    key = call.data.split(":", 1)[1]
    if key == "search":
        await safe_edit(call.message, "🔎 Напиши проблему обычным сообщением. Например: болит зуб, кровоточат дёсны, скол.",
                                     reply_markup=keyboard(["Назад"], "back"))
    elif key == "services":
        await safe_edit(call.message, "🦷 Выбери услугу:", reply_markup=keyboard(SERVICES.keys(), "service"))
    elif key == "explain":
        await safe_edit(call.message, "💬 Выбери объяснение пациенту:", reply_markup=keyboard(SCRIPTS.keys(), "script"))
    elif key == "sales":
        await safe_edit(call.message, "💰 Выбери возражение:", reply_markup=keyboard(SALES.keys(), "sale"))
    elif key == "questions":
        text = "❓ Вопросы для выявления потребности\n\n" + "\n".join(f"{i+1}. {x}" for i, x in enumerate(QUESTIONS))
        await safe_edit(call.message, text, reply_markup=keyboard(["Назад"], "back"))
    elif key == "salesflow":
        await safe_edit(call.message, "🧭 Продажа от первого обращения до записи\n\nВыбери этап:", reply_markup=keyboard(SALES_FLOW.keys(), "salesflow"))
    elif key == "training":
        await safe_edit(call.message, "📚 Выбери тест:", reply_markup=keyboard([f"Вопрос {i+1}" for i in range(len(QUIZ))], "quiz"))
    elif key == "clients":
        await show_client_menu(call.message, call.from_user.id)
    elif key == "favorites":
        await show_favorites(call)
    elif key == "quick":
        await safe_edit(call.message, "⚡ Быстрые ответы для пациентов\n\nВыбери тему:", reply_markup=keyboard(SCRIPTS.keys(), "script"))
    elif key == "recent":
        await show_recent(call)
    elif key == "today":
        await show_today(call)
    elif key == "help":
        await safe_edit(call.message, 
            "ℹ️ Как пользоваться\n\nНажимай разделы меню или пиши запрос обычным текстом. "
            "Карточки содержат описание, этапы, пользу, ограничения и вопросы пациенту. "
            "Не обещай результат, сроки или отсутствие боли. Медицинские решения принимает врач.",
            reply_markup=keyboard(["Назад"], "back"))
    await call.answer()

async def show_item(call, kind, name):
    if (kind, name) not in {(k, n) for k, data in (("problem", PROBLEMS), ("service", SERVICES), ("script", SCRIPTS), ("sale", SALES), ("salesflow", SALES_FLOW)) for n in data}:
        await call.answer("Материал не найден", show_alert=True)
        return
    db_add_recent(call.from_user.id, kind, name)
    kb = InlineKeyboardBuilder()
    kb.button(text="⭐ В избранное", callback_data=f"fav:{kind}:{item_key(kind, name)}")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    await safe_edit(call.message, item_text(kind, name), reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data.startswith("open:"))
async def open_cb(call: CallbackQuery):
    _, kind, key = call.data.split(":", 2)
    name = item_name(kind, key)
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    await show_item(call, kind, name)

@dp.callback_query(F.data.startswith("problem:"))
async def problem_cb(call: CallbackQuery):
    name = item_name("problem", call.data.split(":", 1)[1])
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    await show_item(call, "problem", name)

@dp.callback_query(F.data.startswith("service:"))
async def service_cb(call: CallbackQuery):
    name = item_name("service", call.data.split(":", 1)[1])
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    await show_item(call, "service", name)

@dp.callback_query(F.data.startswith("script:"))
async def script_cb(call: CallbackQuery):
    name = item_name("script", call.data.split(":", 1)[1])
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    await show_item(call, "script", name)

@dp.callback_query(F.data.startswith("sale:"))
async def sale_cb(call: CallbackQuery):
    name = item_name("sale", call.data.split(":", 1)[1])
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    await show_item(call, "sale", name)

@dp.callback_query(F.data.startswith("salesflow:"))
async def salesflow_cb(call: CallbackQuery):
    name = item_name("salesflow", call.data.split(":", 1)[1])
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    await show_item(call, "salesflow", name)

@dp.callback_query(F.data.startswith("fav:"))
async def fav_cb(call: CallbackQuery):
    _, kind, key = call.data.split(":", 2)
    name = item_name(kind, key)
    if not name:
        await call.answer("Материал не найден", show_alert=True)
        return
    db_add_favorite(call.from_user.id, kind, name)
    await call.answer("Добавлено в избранное ⭐", show_alert=True)

async def show_favorites(call: CallbackQuery):
    items = [(row["kind"], row["name"]) for row in db_list_favorites(call.from_user.id)]
    if not items:
        await safe_edit(call.message, "⭐ Избранное пока пустое. Открой карточку материала и нажми «В избранное».", reply_markup=keyboard(["Назад"], "back"))
    else:
        kb = InlineKeyboardBuilder()
        for kind, name in items:
            kb.button(text=name[:60], callback_data=f"open:{kind}:{item_key(kind, name)}")
        kb.button(text="🏠 Главное меню", callback_data="home")
        kb.adjust(1)
        await safe_edit(call.message, "⭐ Сохранённые материалы:", reply_markup=kb.as_markup())

async def show_recent(call: CallbackQuery):
    items = [(row["kind"], row["name"]) for row in db_list_recent(call.from_user.id)]
    if not items:
        await safe_edit(call.message, "🕘 Здесь появятся последние просмотренные материалы.", reply_markup=keyboard(["Назад"], "back"))
        return
    kb = InlineKeyboardBuilder()
    for kind, name in items:
        if name in item_catalog(kind):
            kb.button(text=name[:60], callback_data=f"open:{kind}:{item_key(kind, name)}")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    await safe_edit(call.message, "🕘 Недавно просмотренное:", reply_markup=kb.as_markup())

async def show_today(call: CallbackQuery):
    rows = db_today_clients(call.from_user.id, all_access=has_global_client_access(call.from_user.id))
    if not rows:
        await safe_edit(call.message, "📅 На сегодня нет запланированных или просроченных контактов.\n\nДобавь дату следующего контакта в карточке клиента.", reply_markup=keyboard(["Назад"], "back"))
        return
    kb = InlineKeyboardBuilder()
    for c in rows:
        label = f"{c['followup']} · {c['name']} · {c['status']}"
        kb.button(text=label[:60], callback_data=f"crm:view:{c['id']}")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    await safe_edit(call.message, f"📅 На сегодня и просроченные контакты: {len(rows)}\nВыбери клиента:", reply_markup=kb.as_markup())

@dp.callback_query(F.data == "favorites")
async def favorites_cb(call: CallbackQuery):
    await show_favorites(call)
    await call.answer()

@dp.callback_query(F.data.startswith("quiz:"))
async def quiz_cb(call: CallbackQuery):
    try:
        index = int(call.data.split(":", 1)[1].replace("Вопрос ", "")) - 1
        question, options, correct, explanation = QUIZ[index]
    except (ValueError, IndexError):
        await call.answer("Вопрос не найден", show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    for i, option in enumerate(options):
        kb.button(text=option, callback_data=f"quizans:{index}:{i}")
    kb.button(text="⬅️ К тестам", callback_data="menu:training")
    kb.adjust(1)
    await safe_edit(call.message, "📚 " + question, reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data.startswith("quizans:"))
async def quiz_answer(call: CallbackQuery):
    _, qi, ai = call.data.split(":")
    question, options, correct, explanation = QUIZ[int(qi)]
    result = ("✅ Верно!\n\n" if int(ai) == correct else "Не совсем.\n\n") + explanation
    await safe_edit(call.message, result, reply_markup=keyboard(["Назад"], "back"))
    await call.answer()

@dp.callback_query(F.data.startswith("back:"))
async def back_cb(call: CallbackQuery):
    await home(call.message)
    await call.answer()


async def show_client_menu(message, user_id):
    role = get_role(user_id)
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Добавить клиента", callback_data="crm:add")
    kb.button(text="📋 Список клиентов", callback_data="crm:list")
    kb.button(text="🔍 Найти клиента", callback_data="crm:search")
    kb.button(text="📅 На сегодня", callback_data="menu:today")
    kb.button(text="📊 Моя статистика", callback_data="crm:stats")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    title = "👥 Общая клиентская база" if role in {"owner", "supervisor"} else "👥 Мой журнал клиентов"
    detail = "Владелец и руководитель видят все карточки; менеджер — только свои." if role in {"owner", "supervisor"} else "Здесь хранятся только твои обращения и заметки."
    await safe_edit(message, title + "\n\n" + detail + " Контакты, услуга, статус и дата следующего контакта.", reply_markup=kb.as_markup())

def client_keyboard(client_id, can_edit=True, is_owner=False):
    kb = InlineKeyboardBuilder()
    if can_edit:
        kb.button(text="📝 Добавить заметку", callback_data=f"crm:note:{client_id}")
        kb.button(text="🔄 Изменить статус", callback_data=f"crm:status:{client_id}")
        kb.button(text="📅 Изменить дату контакта", callback_data=f"crm:date:{client_id}")
    if is_owner:
        kb.button(text="🗑 Удалить клиента", callback_data=f"crm:delete:{client_id}")
    kb.button(text="⬅️ К списку", callback_data="crm:list")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    return kb.as_markup()

async def send_client_card(target, user_id, client_id, edit=False):
    role = get_role(user_id)
    all_access = role in {"owner", "supervisor"}
    c = db_get_client(user_id, client_id, all_access=all_access)
    if not c:
        msg = "Клиент не найден. Возможно, карточка уже недоступна."
        if edit:
            await safe_edit(target, msg, reply_markup=keyboard(["Назад"], "back"))
        else:
            await target.answer(msg)
        return
    notes = db_notes(user_id, client_id, all_access=all_access)
    note_text = "\n".join(f"• {n['created_at']}: {n['note']}" for n in notes) if notes else "Пока нет заметок."
    text = (f"👤 Клиент №{c['id']} — {c['name']}\n\nТелефон: {c['phone'] or 'не указан'}\n"
            f"Интерес: {c['service'] or 'не указано'}\nИсточник: {c['source'] or 'не указан'}\n"
            f"Статус: {c['status']}\nСледующий контакт: {c['followup'] or 'не назначен'}\n"
            f"Комментарий: {c['comment'] or 'нет'}\n\nИстория заметок:\n{note_text}")
    if edit:
        await safe_edit(target, text, reply_markup=client_keyboard(client_id, can_edit=role != "supervisor", is_owner=role == "owner"))
    else:
        await target.answer(text, reply_markup=client_keyboard(client_id, can_edit=role != "supervisor", is_owner=role == "owner"))

@dp.callback_query(F.data.startswith("crm:delete:"))
async def crm_delete_confirm(call: CallbackQuery):
    if get_role(call.from_user.id) != "owner":
        await call.answer("Удалять клиентов может только владелец.", show_alert=True)
        return
    try:
        client_id = int(call.data.rsplit(":", 1)[1])
    except ValueError:
        await call.answer("Некорректный номер карточки", show_alert=True)
        return
    if not db_get_client(call.from_user.id, client_id, all_access=True):
        await call.answer("Клиент не найден", show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="Да, удалить", callback_data=f"crm:deleteyes:{client_id}")
    kb.button(text="Отмена", callback_data=f"crm:view:{client_id}")
    kb.adjust(1)
    await safe_edit(call.message, "⚠️ Удалить эту карточку клиента вместе со всеми заметками? Это действие нельзя отменить.", reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data.startswith("crm:deleteyes:"))
async def crm_delete_yes(call: CallbackQuery):
    if get_role(call.from_user.id) != "owner":
        await call.answer("Удалять клиентов может только владелец.", show_alert=True)
        return
    try:
        client_id = int(call.data.rsplit(":", 1)[1])
    except ValueError:
        await call.answer("Некорректный номер карточки", show_alert=True)
        return
    if db_delete_client(client_id):
        await safe_edit(call.message, "✅ Карточка клиента и связанные заметки удалены.", reply_markup=keyboard(["Назад"], "back"))
        await call.answer("Клиент удалён")
    else:
        await call.answer("Карточка уже не найдена", show_alert=True)

@dp.callback_query(F.data == "crm:add")
async def crm_add(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(ClientForm.name)
    await call.message.answer("➕ Новый клиент\n\nНапиши имя клиента. Для отмены отправь /cancel.")
    await call.answer()

@dp.message(ClientForm.name)
async def crm_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2 or len(name) > 80:
        await message.answer("Укажи имя от 2 до 80 символов.")
        return
    await state.update_data(name=name)
    await state.set_state(ClientForm.phone)
    await message.answer("Укажи телефон клиента или отправь «-», если пока не хочешь его сохранять.")

@dp.message(ClientForm.phone)
async def crm_phone(message: Message, state: FSMContext):
    phone = message.text.strip()
    if phone != "-" and len(phone) > 40:
        await message.answer("Слишком длинный номер. Попробуй ещё раз или отправь «-».")
        return
    await state.update_data(phone="" if phone == "-" else phone)
    await state.set_state(ClientForm.service)
    await message.answer("Какая услуга интересует клиента? Например: имплантация, коронка, гигиена. Можно «-».")

@dp.message(ClientForm.service)
async def crm_service(message: Message, state: FSMContext):
    value = message.text.strip()
    await state.update_data(service="" if value == "-" else value[:120])
    await state.set_state(ClientForm.source)
    await message.answer("Откуда пришёл клиент? Например: звонок, сайт, мессенджер, рекомендация. Можно «-».")

@dp.message(ClientForm.source)
async def crm_source(message: Message, state: FSMContext):
    value = message.text.strip()
    await state.update_data(source="" if value == "-" else value[:120])
    await state.set_state(ClientForm.status)
    await message.answer("Выбери статус:\n" + "\n".join(f"{i+1}. {v}" for i,v in enumerate(CLIENT_STATUSES)) + "\nОтправь номер статуса или «-» для «Новый».")

@dp.message(ClientForm.status)
async def crm_status(message: Message, state: FSMContext):
    value = message.text.strip()
    if value == "-":
        status = "Новый"
    elif value.isdigit() and 1 <= int(value) <= len(CLIENT_STATUSES):
        status = CLIENT_STATUSES[int(value)-1]
    elif value in CLIENT_STATUSES:
        status = value
    else:
        await message.answer("Отправь номер из списка или название статуса.")
        return
    await state.update_data(status=status)
    await state.set_state(ClientForm.followup)
    await message.answer("Дата следующего контакта в формате ГГГГ-ММ-ДД, например 2026-12-05. Если не нужна — отправь «-».")

@dp.message(ClientForm.followup)
async def crm_followup(message: Message, state: FSMContext):
    value = message.text.strip()
    if value == "-":
        value = ""
    elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        await message.answer("Нужен формат ГГГГ-ММ-ДД, например 2026-12-05, или «-».")
        return
    else:
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            await message.answer("Такой даты нет. Проверь дату или отправь «-».")
            return
    await state.update_data(followup=value)
    await state.set_state(ClientForm.comment)
    await message.answer("Короткий комментарий по обращению или «-». Не записывай диагнозы и медицинские подробности.")

@dp.message(ClientForm.comment)
async def crm_comment(message: Message, state: FSMContext):
    value = message.text.strip()
    data = await state.get_data()
    data["comment"] = "" if value == "-" else value[:500]
    client_id = db_add_client(message.from_user.id, data)
    await state.clear()
    await message.answer(f"✅ Клиент сохранён. Номер карточки: {client_id}")
    await send_client_card(message, message.from_user.id, client_id, edit=False)

@dp.callback_query(F.data == "crm:list")
async def crm_list(call: CallbackQuery):
    rows = db_list_clients(call.from_user.id, all_access=has_global_client_access(call.from_user.id))
    if not rows:
        await safe_edit(call.message, "📋 Клиентов пока нет. Нажми «Добавить клиента», чтобы создать первую карточку.", reply_markup=keyboard(["Назад"], "back"))
    else:
        kb = InlineKeyboardBuilder()
        for c in rows:
            label = f"{c['name']} · {c['status']}"
            if c['followup']:
                label += f" · {c['followup']}"
            kb.button(text=label[:60], callback_data=f"crm:view:{c['id']}")
        kb.button(text="⬅️ В журнал", callback_data="menu:clients")
        kb.button(text="🏠 Главное меню", callback_data="home")
        kb.adjust(1)
        await safe_edit(call.message, "📋 Последние клиенты (до 30):", reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data == "crm:search")
async def crm_search_start(call: CallbackQuery, state: FSMContext):
    # Clear stale form data (e.g. client_id/date_mode) before entering search mode.
    await state.clear()
    await state.set_state(ClientNoteForm.note)
    await state.update_data(search_mode=True)
    await call.message.answer("🔍 Напиши имя, телефон или услугу для поиска по своим клиентам. Для отмены — /cancel.")
    await call.answer()

@dp.callback_query(F.data.startswith("crm:view:"))
async def crm_view(call: CallbackQuery):
    client_id = int(call.data.rsplit(":", 1)[1])
    await send_client_card(call.message, call.from_user.id, client_id, edit=True)
    await call.answer()

@dp.callback_query(F.data.startswith("crm:note:"))
async def crm_note_start(call: CallbackQuery, state: FSMContext):
    if get_role(call.from_user.id) == "supervisor":
        await call.answer("Режим просмотра: изменение карточек недоступно.", show_alert=True)
        return
    client_id = int(call.data.rsplit(":", 1)[1])
    if not db_get_client(call.from_user.id, client_id, all_access=has_global_client_access(call.from_user.id)):
        await call.answer("Клиент не найден", show_alert=True)
        return
    await state.clear()
    await state.set_state(ClientNoteForm.note)
    await state.update_data(client_id=client_id, search_mode=False)
    await call.message.answer("Напиши заметку по общению. Не добавляй диагнозы и медицинские подробности. Для отмены — /cancel.")
    await call.answer()

@dp.message(ClientNoteForm.note)
async def crm_note_or_search(message: Message, state: FSMContext):
    data = await state.get_data()
    value = message.text.strip()
    if data.get("search_mode"):
        await state.clear()
        rows = db_search_clients(message.from_user.id, value, all_access=has_global_client_access(message.from_user.id))
        if not rows:
            await message.answer("Ничего не найдено в твоём журнале.", reply_markup=main_keyboard(message.from_user.id))
            return
        kb = InlineKeyboardBuilder()
        for c in rows:
            kb.button(text=f"{c['name']} · {c['status']}"[:60], callback_data=f"crm:view:{c['id']}")
        kb.button(text="🏠 Главное меню", callback_data="home")
        kb.adjust(1)
        await message.answer("Результаты поиска:", reply_markup=kb.as_markup())
        return
    if data.get("date_mode"):
        client_id = data.get("client_id")
        if value == "-":
            value = ""
        elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            await message.answer("Нужен формат ГГГГ-ММ-ДД или «-», чтобы очистить дату.")
            return
        else:
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                await message.answer("Такой даты нет. Проверь дату или отправь «-».")
                return
        db_update_client(message.from_user.id, client_id, "followup", value, all_access=get_role(message.from_user.id)=="owner")
        await state.clear()
        await message.answer("✅ Дата следующего контакта обновлена.")
        await send_client_card(message, message.from_user.id, client_id, edit=False)
        return
    client_id = data.get("client_id")
    if client_id:
        db_add_note(message.from_user.id, client_id, value[:500], all_access=get_role(message.from_user.id)=="owner")
        await state.clear()
        await message.answer("✅ Заметка сохранена.")
        await send_client_card(message, message.from_user.id, client_id, edit=False)

@dp.callback_query(F.data.startswith("crm:status:"))
async def crm_status_menu(call: CallbackQuery):
    if get_role(call.from_user.id) == "supervisor":
        await call.answer("Режим просмотра: изменение карточек недоступно.", show_alert=True)
        return
    client_id = int(call.data.rsplit(":", 1)[1])
    if not db_get_client(call.from_user.id, client_id, all_access=has_global_client_access(call.from_user.id)):
        await call.answer("Клиент не найден", show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    for i, status in enumerate(CLIENT_STATUSES):
        kb.button(text=status, callback_data=f"crm:setstatus:{client_id}:{i}")
    kb.button(text="⬅️ К карточке", callback_data=f"crm:view:{client_id}")
    kb.adjust(1)
    await safe_edit(call.message, "Выбери новый статус:", reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data.startswith("crm:setstatus:"))
async def crm_set_status(call: CallbackQuery):
    if get_role(call.from_user.id) == "supervisor":
        await call.answer("Режим просмотра: изменение карточек недоступно.", show_alert=True)
        return
    _, _, client_id, status_index = call.data.split(":", 3)
    client_id = int(client_id)
    try:
        status = CLIENT_STATUSES[int(status_index)]
    except (ValueError, IndexError):
        await call.answer("Статус не найден", show_alert=True)
        return
    if not db_get_client(call.from_user.id, client_id, all_access=get_role(call.from_user.id)=="owner"):
        await call.answer("Клиент не найден", show_alert=True)
        return
    db_update_client(call.from_user.id, client_id, "status", status, all_access=get_role(call.from_user.id)=="owner")
    await send_client_card(call.message, call.from_user.id, client_id, edit=True)
    await call.answer("Статус обновлён")

@dp.callback_query(F.data.startswith("crm:date:"))
async def crm_date_start(call: CallbackQuery, state: FSMContext):
    if get_role(call.from_user.id) == "supervisor":
        await call.answer("Режим просмотра: изменение карточек недоступно.", show_alert=True)
        return
    client_id = int(call.data.rsplit(":", 1)[1])
    if not db_get_client(call.from_user.id, client_id, all_access=has_global_client_access(call.from_user.id)):
        await call.answer("Клиент не найден", show_alert=True)
        return
    await state.clear()
    await state.set_state(ClientNoteForm.note)
    await state.update_data(date_mode=True, client_id=client_id)
    await call.message.answer("Отправь новую дату следующего контакта в формате ГГГГ-ММ-ДД или «-», чтобы очистить дату.")
    await call.answer()

@dp.callback_query(F.data == "crm:stats")
async def crm_stats(call: CallbackQuery):
    total, by_status, due = db_stats(call.from_user.id, all_access=has_global_client_access(call.from_user.id))
    lines = [f"• {s}: {by_status.get(s, 0)}" for s in CLIENT_STATUSES]
    await safe_edit(call.message, "📊 Моя статистика\n\n" + f"Всего клиентов: {total}\nКонтакт запланирован на сегодня или просрочен: {due}\n\n" + "\n".join(lines), reply_markup=keyboard(["Назад"], "back"))
    await call.answer()


@dp.callback_query(F.data == "staff:menu")
async def staff_menu(call: CallbackQuery):
    if get_role(call.from_user.id) != "owner":
        await call.answer("Только владелец может управлять сотрудниками.", show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Добавить сотрудника", callback_data="staff:add")
    kb.button(text="👥 Список сотрудников", callback_data="staff:list")
    kb.button(text="🏠 Главное меню", callback_data="home")
    kb.adjust(1)
    await safe_edit(call.message, "⚙️ Управление сотрудниками\n\nДобавляй сотрудников по их числовому Telegram ID. Менеджер работает со своими клиентами, руководитель видит общую базу только для просмотра.", reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data == "staff:add")
async def staff_add_start(call: CallbackQuery, state: FSMContext):
    if get_role(call.from_user.id) != "owner":
        await call.answer("Недостаточно прав", show_alert=True)
        return
    await state.clear()
    await state.set_state(StaffForm.user_id)
    await call.message.answer("Отправь числовой Telegram ID сотрудника. После добавления он сможет открыть бота. Для отмены — /cancel.")
    await call.answer()

@dp.message(StaffForm.user_id)
async def staff_user_id(message: Message, state: FSMContext):
    if get_role(message.from_user.id) != "owner":
        await state.clear()
        return
    value = message.text.strip()
    if not value.isdigit() or int(value) <= 0 or int(value) == OWNER_ID:
        await message.answer("Нужен корректный числовой Telegram ID другого пользователя.")
        return
    await state.update_data(staff_user_id=int(value))
    await state.set_state(StaffForm.role)
    await message.answer("Выбери роль: отправь 1 — Менеджер; 2 — Руководитель (просмотр общей базы и статистики).")

@dp.message(StaffForm.role)
async def staff_role(message: Message, state: FSMContext):
    if get_role(message.from_user.id) != "owner":
        await state.clear()
        return
    value = message.text.strip()
    roles = {"1": "manager", "2": "supervisor"}
    if value not in roles:
        await message.answer("Отправь 1 для менеджера или 2 для руководителя.")
        return
    data = await state.get_data()
    db_set_staff(data["staff_user_id"], roles[value])
    await state.clear()
    label = "Менеджер" if roles[value] == "manager" else "Руководитель"
    await message.answer(f"✅ Сотрудник {data['staff_user_id']} добавлен. Роль: {label}.", reply_markup=main_keyboard(message.from_user.id))

@dp.callback_query(F.data == "staff:list")
async def staff_list(call: CallbackQuery):
    if get_role(call.from_user.id) != "owner":
        await call.answer("Недостаточно прав", show_alert=True)
        return
    rows = db_staff_list()
    kb = InlineKeyboardBuilder()
    lines = []
    for row in rows:
        role_label = "Менеджер" if row["role"] == "manager" else "Руководитель"
        state_label = "активен" if row["active"] else "отключён"
        lines.append(f"• {row['user_id']} — {role_label} ({state_label})")
        if row["active"]:
            kb.button(text=f"🚫 Отключить {row['user_id']}", callback_data=f"staff:disable:{row['user_id']}")
    kb.button(text="⬅️ Назад", callback_data="staff:menu")
    kb.adjust(1)
    await safe_edit(call.message, "👥 Сотрудники\n\n" + ("\n".join(lines) if lines else "Сотрудников пока нет."), reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data.startswith("staff:disable:"))
async def staff_disable(call: CallbackQuery):
    if get_role(call.from_user.id) != "owner":
        await call.answer("Недостаточно прав", show_alert=True)
        return
    try:
        staff_id = int(call.data.rsplit(":", 1)[1])
    except ValueError:
        await call.answer("Некорректный ID", show_alert=True)
        return
    db_staff_disable(staff_id)
    await call.answer("Доступ отключён")
    await staff_list(call)


async def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в переменных окружения")
    if not OWNER_ID:
        raise RuntimeError("Не задан OWNER_ID: добавь свой Telegram ID в переменные окружения FadeHost")
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    init_db()
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
