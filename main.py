import asyncio
import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from database import (
    connect,
    create_tables,
    add_car,
    get_all_rents,
    show_all_cars,
    get_car,
    chek_rent,
    add_rent,
    get_my_rents,
    delete_rent    
)   
load_dotenv()
bot = Bot(token=os.getenv('BOT_TOKEN'))
dp = Dispatcher()
ADMIN = int(os.getenv('ADMIN'))


def user_menu():
    user_menu = [
        [KeyboardButton(text='🚗 Мошинҳо'), KeyboardButton(text='📋 Иҷораҳои ман')],
        [KeyboardButton(text='➕ Иловаи мошин')]
    ]
    return ReplyKeyboardMarkup(keyboard=user_menu, resize_keyboard=True)


def get_cancel_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='❌ Бекор кардани амал')]
        ],
        resize_keyboard=True
    )
# -------------------------------------------------------------------------
class Addcar(StatesGroup):
    model = State()
    price_per_day = State()

class Addrent(StatesGroup):
    full_name = State()
    days = State()

@dp.message(F.text == '/start')
async def start_bot(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    await message.answer(
        f"Хуш омадед ба арендаи мошинхо @{user.username}",
        reply_markup=user_menu()
    )

@dp.message(F.text == 'Cancel')
async def cancel_fsm(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Canceled",
        reply_markup=user_menu()
    )
# -----------------------------------------

@dp.message(F.text == '➕ Иловаи мошин')
async def add_car_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN:
        await message.answer("Only Admin can choose this func")
        return

    await message.answer("Model of car: ")
    await state.set_state(Addcar.model)


@dp.message(Addcar.model)
async def step_model(message: Message, state: FSMContext):
    await state.update_data(model=message.text)
    await message.answer("Price per day ")
    await state.set_state(Addcar.price_per_day)


@dp.message(Addcar.price_per_day)
async def step_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Onlu numbers")
        return
    data = await state.get_data()
    res = await add_car(data['model'], int(message.text))
    if res:
        await message.answer("Car added sucsecfully")
    else:
        await message.answer("Car did not added sucsecfully")
    await state.clear()
    
# ---------------------------------------------
@dp.message(F.text == '🚗 Мошинҳо')
async def show_cars(message: Message):
    all_cars = await show_all_cars()
    if not all_cars:
        await message.answer("Ҳоло мошин нест")
        return

    button = []
    for i in all_cars:
        btn = InlineKeyboardButton(
            text=f"{i['model']} ---- {i['price_per_day']} day",callback_data=f"car:{i['id']}"
        )
        button.append([btn])
    markup = InlineKeyboardMarkup(inline_keyboard=button )
    await message.answer("Choose car", reply_markup=markup)

# ------------------------------------------------------------------
@dp.callback_query(F.data == '<---back')
async def back_to_list(call: CallbackQuery):
    all_cars = await show_all_cars()
    if not all_cars:
        await call.message.edit_text("did not car ")
        await call.answer()
        return
    btn = []
    for i in all_cars:
        button = InlineKeyboardButton(
            text=f"{i['model']}  {i['price_per_day']} day",
            callback_data=f"car:{i['id']}"
        )
        btn.append([button])
    markup = InlineKeyboardMarkup(inline_keyboard=btn)
    await call.message.edit_text("Choose car what do u want", reply_markup=markup)
    await call.answer()


@dp.callback_query(F.data.startswith('car:'))
async def car_info(call: CallbackQuery):
    car_id = int(call.data.split(':')[-1])
    car = await get_car(car_id)
    buttons = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='🔑 rent', callback_data=f"rent:{car['id']}")],
            [InlineKeyboardButton(text='⬅️ Back', callback_data="<---back")]
        ]
    )
    await call.message.edit_text(
        f"Model of car: {car['model']}\n"
        f"Proice per day: {car['price_per_day']}",
        reply_markup=buttons
    )


# ----------------------------------------------------------

@dp.callback_query(F.data.startswith('rent:'))
async def start_rent(call: CallbackQuery, state: FSMContext):
    car_id = int(call.data.split(':')[-1])

    already = await chek_rent(call.from_user.id, car_id)
    if already:
        await call.message.answer("u rented this car")
        return

    await state.update_data(car_id=car_id)
    await call.message.answer("Enter ur name ", )
    await state.set_state(Addrent.full_name)

@dp.message(Addrent.full_name)
async def step_rent_name(message: Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await message.answer("Skolko days u want rent this car")
    await state.set_state(Addrent.days)


@dp.message(Addrent.days)
async def step_rent_days(message: Message, state: FSMContext):
    if not message.text.isdigit() or not (1 <= int(message.text) <= 30):
        await message.answer("only beetween 1 and 30")
        return
    all_days = int(message.text)
    data = await state.get_data()
    car = await get_car(data['car_id'])
    tt_price = car['price_per_day'] * all_days

    res = await add_rent(message.from_user.id,data['car_id'],data['full_name'],all_days)
    if res:
        await message.answer(
            f"🚗 Car: {car['model']}\n"
            f"Days: {all_days} day\n"
            f"Price {tt_price}",
        )
    else:
        await message.answer("Error tru again")
    await state.clear()



@dp.message(F.text == '📋 Иҷораҳои ман')
async def show_my_rents(message: Message):
    user = message.from_user
    all_my_rents = await get_my_rents(user.id)
    if not all_my_rents:
        await message.answer("U do not have any cars")
        return

    for i in all_my_rents:
        all_my_totals = i['price_per_day']*i['days']
        button = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text='❌ Cancel', callback_data=f"cancel:{i['id']}")]
            ]
        )
        await message.answer(
            f"🚗 MOdel {i['model']}\n"
            f" Days: {i['days']}\n"
            f"All_price of days: {all_my_totals}",
            reply_markup=button
        )

@dp.callback_query(F.data.startswith('cancel:'))
async def cancel_rent(call: CallbackQuery):
    rent_id = int(call.data.split(':')[-1])
    res = await delete_rent(rent_id)
    if res:
        await call.message.edit_text("u canceled ur rent")
    else:
        await call.message.answer("ERROR try plz again")

# ----------------------------------------------------------
@dp.message(F.text =='/rents')
async def my_all_rents(message: Message):
    if message.from_user.id != ADMIN:
        await message.answer("Only admin can watch res")
        return
    all_rents = await get_all_rents()
    if not all_rents:
        await message.answer("now u does not have any rent ")
        return

    text = ""
    for i in all_rents:
        text+=f"{i['full_name']}----{i['model']}----{i['days']} day \n "
    await message.answer(text)



async def main():
    print("Bot started!!")
    await connect()
    await create_tables()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())






















