import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

conn = None


async def connect():
    global conn
    try:
        conn = await asyncpg.create_pool(
            database=os.getenv('DB_NAME'),
            user=os.getenv('USER'),
            password=os.getenv('PASSWORD'),
            host=os.getenv('HOST'),
            port=os.getenv('PORT')
        )
        print("Connected db")
    except Exception as e:
        print("ERROR: ", e)

async def create_tables():
    try:
        await conn.execute("""
        create table if not exists cars(
            id SERIAL PRIMARY KEY,
            model VARCHAR(255) NOT NULL,
            price_per_day INT CHECK(price_per_day > 0)
        );
        create table if not exists rents(
            id SERIAL PRIMARY KEY,
            tg_id BIGINT NOT NULL,
            car_id INT REFERENCES cars(id) ,
            full_name VARCHAR(255) NOT NULL,
            days INT CHECK(days between 1 and 30)
        );
        """)
        print("Tables Created")
    except Exception as e:
        print("ERROR: ", e)
# ---------------------------------------------

async def add_car(model, price_per_day):
    try:
        res = await conn.execute(
            "INSERT INTO cars(model, price_per_day) VALUES($1, $2)",
            model, price_per_day
        )
        return res
    except Exception as e:
        print("ERROR: ", e)
        return False


async def show_all_cars():
    try:
        res = await conn.fetch("select * from cars ")
        return res
    except Exception as e:
        print("ERROR: ", e)
        return False


async def get_car(car_id):
    try:
        res = await conn.fetchrow("select * from cars where id = $1", car_id)
        return res
    except Exception as e:
        print("ERROR: ", e)
        return False



async def chek_rent(tg_id, car_id):
    try:
        res = await conn.fetchrow(
            "SELECT * FROM rents WHERE tg_id = $1 AND car_id = $2",
            tg_id, car_id
        )
        return res
    except Exception as e:
        print("ERROR: ", e)
        return False



async def add_rent(tg_id, car_id, full_name, days):
    try:
        res = await conn.execute(
            "insert into rents(tg_id, car_id, full_name, days) values($1, $2, $3, $4)",tg_id, car_id, full_name, days)
        return res
    except Exception as e:
        print("ERROR: ", e)
        return False


async def get_my_rents(tg_id):
    try:
        res = await conn.fetch("""select r.id, r.days, c.model, c.price_per_day from rents as r
        join cars as c on c.id = r.car_id
        where r.tg_id = $1
        """, tg_id)
        return res
    except Exception as e:
        print("ERROR: ", e)
        return []


async def delete_rent(rent_id):
    try:
        res = await conn.execute("delete from rents where  id = $1", rent_id)
        return res
    except Exception as e:
        print("ERROR: ", e)
        return False


async def get_all_rents():
    try:
        res = await conn.fetch("""select r.full_name, r.days, c.model from rents as r
            join cars as c on c.id = r.car_id
        """)
        return res
    except Exception as e:
        print("ERROR: ", e)
        return []



