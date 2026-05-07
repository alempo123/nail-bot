import aiosqlite
from datetime import datetime

DB_PATH = "nail_bot.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE,
            name TEXT NOT NULL,
            phone TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            duration INTEGER NOT NULL DEFAULT 60,
            active INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            service_id INTEGER,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT DEFAULT 'confirmed',
            notes TEXT,
            reminded_24h INTEGER DEFAULT 0,
            reminded_2h INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (client_id) REFERENCES clients(id),
            FOREIGN KEY (service_id) REFERENCES services(id)
        );

        CREATE TABLE IF NOT EXISTS finances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            amount INTEGER NOT NULL,
            description TEXT,
            date TEXT DEFAULT (date('now')),
            appointment_id INTEGER
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            appointment_id INTEGER,
            rating INTEGER,
            text TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (client_id) REFERENCES clients(id)
        );
        """)

        # Добавляем стандартные услуги если таблица пустая
        cursor = await db.execute("SELECT COUNT(*) FROM services")
        count = (await cursor.fetchone())[0]
        if count == 0:
            await db.executemany(
                "INSERT INTO services (name, price, duration) VALUES (?, ?, ?)",
                [
                    ("Маникюр", 2500, 60),
                    ("Педикюр", 3000, 90),
                    ("Маникюр + Педикюр", 5000, 150),
                    ("Наращивание ногтей", 4000, 120),
                    ("Снятие покрытия", 500, 30),
                    ("Дизайн (1 ноготь)", 100, 10),
                ]
            )
        await db.commit()


# ── КЛИЕНТЫ ──────────────────────────────────────────────

async def get_or_create_client(telegram_id: int, name: str, phone: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM clients WHERE telegram_id = ?", (telegram_id,)
        )
        client = await cursor.fetchone()
        if not client:
            await db.execute(
                "INSERT INTO clients (telegram_id, name, phone) VALUES (?, ?, ?)",
                (telegram_id, name, phone)
            )
            await db.commit()
            cursor = await db.execute(
                "SELECT * FROM clients WHERE telegram_id = ?", (telegram_id,)
            )
            client = await cursor.fetchone()
        return dict(client)


async def get_client_by_telegram_id(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM clients WHERE telegram_id = ?", (telegram_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_all_clients():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM clients ORDER BY name"
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def update_client(telegram_id: int, name: str, phone: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE clients SET name=?, phone=? WHERE telegram_id=?",
            (name, phone, telegram_id)
        )
        await db.commit()


# ── УСЛУГИ ───────────────────────────────────────────────

async def get_services(active_only=True):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM services"
        if active_only:
            query += " WHERE active = 1"
        query += " ORDER BY name"
        cursor = await db.execute(query)
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def add_service(name: str, price: int, duration: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO services (name, price, duration) VALUES (?, ?, ?)",
            (name, price, duration)
        )
        await db.commit()


async def update_service(service_id: int, name: str, price: int, duration: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE services SET name=?, price=?, duration=? WHERE id=?",
            (name, price, duration, service_id)
        )
        await db.commit()


async def delete_service(service_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE services SET active=0 WHERE id=?", (service_id,))
        await db.commit()


async def get_service_by_id(service_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM services WHERE id=?", (service_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


# ── ЗАПИСИ ───────────────────────────────────────────────

async def get_booked_times(date: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT time FROM appointments WHERE date=? AND status != 'cancelled'",
            (date,)
        )
        rows = await cursor.fetchall()
        return [r[0] for r in rows]


async def create_appointment(client_id: int, service_id: int, date: str, time: str, notes: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO appointments (client_id, service_id, date, time, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (client_id, service_id, date, time, notes)
        )
        await db.commit()
        return cursor.lastrowid


async def get_appointments_for_date(date: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT a.*, c.name as client_name, c.phone, c.telegram_id,
                      s.name as service_name, s.price
               FROM appointments a
               JOIN clients c ON a.client_id = c.id
               JOIN services s ON a.service_id = s.id
               WHERE a.date = ? AND a.status != 'cancelled'
               ORDER BY a.time""",
            (date,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_client_appointments(client_id: int, upcoming=True):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        today = datetime.now().strftime("%Y-%m-%d")
        op = ">=" if upcoming else "<"
        cursor = await db.execute(
            f"""SELECT a.*, s.name as service_name, s.price
                FROM appointments a
                JOIN services s ON a.service_id = s.id
                WHERE a.client_id = ? AND a.date {op} ? AND a.status != 'cancelled'
                ORDER BY a.date, a.time""",
            (client_id, today)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def cancel_appointment(appointment_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE appointments SET status='cancelled' WHERE id=?",
            (appointment_id,)
        )
        await db.commit()


async def get_upcoming_appointments_for_reminder(hours: int):
    """Получить записи которым нужно отправить напоминание через hours часов"""
    from datetime import timedelta
    target = datetime.now() + timedelta(hours=hours)
    target_date = target.strftime("%Y-%m-%d")
    target_time = target.strftime("%H:%M")
    # Окно ±30 минут
    target_min = (target - timedelta(minutes=30)).strftime("%H:%M")
    target_max = (target + timedelta(minutes=30)).strftime("%H:%M")

    col = "reminded_24h" if hours == 24 else "reminded_2h"

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            f"""SELECT a.*, c.telegram_id, c.name as client_name,
                       s.name as service_name
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                JOIN services s ON a.service_id = s.id
                WHERE a.date = ? AND a.time BETWEEN ? AND ?
                  AND a.status = 'confirmed' AND a.{col} = 0""",
            (target_date, target_min, target_max)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def mark_reminded(appointment_id: int, hours: int):
    col = "reminded_24h" if hours == 24 else "reminded_2h"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE appointments SET {col}=1 WHERE id=?", (appointment_id,)
        )
        await db.commit()


async def get_all_upcoming_appointments():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        today = datetime.now().strftime("%Y-%m-%d")
        cursor = await db.execute(
            """SELECT a.*, c.name as client_name, c.phone, s.name as service_name, s.price
               FROM appointments a
               JOIN clients c ON a.client_id = c.id
               JOIN services s ON a.service_id = s.id
               WHERE a.date >= ? AND a.status = 'confirmed'
               ORDER BY a.date, a.time
               LIMIT 20""",
            (today,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ── ФИНАНСЫ ──────────────────────────────────────────────

async def add_income(amount: int, description: str, appointment_id: int = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO finances (type, amount, description, appointment_id) VALUES ('income', ?, ?, ?)",
            (amount, description, appointment_id)
        )
        await db.commit()


async def add_expense(amount: int, description: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO finances (type, amount, description) VALUES ('expense', ?, ?)",
            (amount, description)
        )
        await db.commit()


async def get_finance_stats(period: str = "month"):
    async with aiosqlite.connect(DB_PATH) as db:
        if period == "month":
            date_filter = "strftime('%Y-%m', date) = strftime('%Y-%m', 'now')"
        elif period == "week":
            date_filter = "date >= date('now', '-7 days')"
        else:
            date_filter = "strftime('%Y', date) = strftime('%Y', 'now')"

        cursor = await db.execute(
            f"""SELECT type, SUM(amount) as total
                FROM finances WHERE {date_filter}
                GROUP BY type"""
        )
        rows = await cursor.fetchall()
        result = {"income": 0, "expense": 0}
        for row in rows:
            result[row[0]] = row[1] or 0
        return result


async def get_finance_history(limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM finances ORDER BY date DESC, id DESC LIMIT ?",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ── ОТЗЫВЫ ───────────────────────────────────────────────

async def add_review(client_id: int, appointment_id: int, rating: int, text: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO reviews (client_id, appointment_id, rating, text) VALUES (?, ?, ?, ?)",
            (client_id, appointment_id, rating, text)
        )
        await db.commit()


async def get_reviews(limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT r.*, c.name as client_name
               FROM reviews r
               JOIN clients c ON r.client_id = c.id
               ORDER BY r.created_at DESC LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_average_rating():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT AVG(rating), COUNT(*) FROM reviews")
        row = await cursor.fetchone()
        return round(row[0] or 0, 1), row[1] or 0
