import psycopg2

# ===== ФУНКЦИИ ДЛЯ РАБОТЫ С БД =====

def create_db(conn):
    """Создание таблиц clients и phones"""
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS phones (
                id SERIAL PRIMARY KEY,
                client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                phone VARCHAR(20) NOT NULL,
                UNIQUE (client_id, phone)
            );
        """)
    conn.commit()


def add_client(conn, first_name, last_name, email, phones=None):
    """Добавление клиента и его телефонов"""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO clients (first_name, last_name, email)
            VALUES (%s, %s, %s) RETURNING id;
        """, (first_name, last_name, email))
        client_id = cur.fetchone()[0]

        if phones:
            for p in phones:
                cur.execute("INSERT INTO phones (client_id, phone) VALUES (%s, %s);", (client_id, p))

    conn.commit()
    return client_id


def add_phone(conn, client_id, phone):
    """Добавление телефона существующему клиенту"""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO phones (client_id, phone)
            VALUES (%s, %s) ON CONFLICT DO NOTHING;
        """, (client_id, phone))
    conn.commit()


def change_client(conn, client_id, first_name=None, last_name=None, email=None, phones=None):
    """Изменение данных клиента. Если передан phones, список телефонов заменяется полностью"""
    with conn.cursor() as cur:
        if first_name:
            cur.execute("UPDATE clients SET first_name=%s WHERE id=%s;", (first_name, client_id))
        if last_name:
            cur.execute("UPDATE clients SET last_name=%s WHERE id=%s;", (last_name, client_id))
        if email:
            cur.execute("UPDATE clients SET email=%s WHERE id=%s;", (email, client_id))

        if phones is not None:  # заменяем все телефоны
            cur.execute("DELETE FROM phones WHERE client_id=%s;", (client_id,))
            for p in phones:
                cur.execute("INSERT INTO phones (client_id, phone) VALUES (%s, %s);", (client_id, p))

    conn.commit()


def delete_phone(conn, client_id, phone):
    """Удаление телефона клиента"""
    with conn.cursor() as cur:
        cur.execute("DELETE FROM phones WHERE client_id=%s AND phone=%s;", (client_id, phone))
    conn.commit()


def delete_client(conn, client_id):
    """Удаление клиента (телефоны удаляются каскадно)"""
    with conn.cursor() as cur:
        cur.execute("DELETE FROM clients WHERE id=%s;", (client_id,))
    conn.commit()


def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    """Поиск клиента по имени, фамилии, email или телефону"""
    with conn.cursor() as cur:
        query = """
            SELECT c.id, c.first_name, c.last_name, c.email, COALESCE(p.phone, 'нет')
            FROM clients c
            LEFT JOIN phones p ON c.id = p.client_id
        """
        conditions: list[str] = []
        params: list[str] = []

        if first_name:
            conditions.append("c.first_name ILIKE %s")
            params.append(f"%{first_name}%")
        if last_name:
            conditions.append("c.last_name ILIKE %s")
            params.append(f"%{last_name}%")
        if email:
            conditions.append("c.email ILIKE %s")
            params.append(f"%{email}%")
        if phone:
            conditions.append("p.phone=%s")
            params.append(phone)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        cur.execute(query, tuple(params))
        return cur.fetchall()


if __name__ == "__main__":
    with psycopg2.connect(database="clients_db", user="postgres", password="postgres", host="localhost", port=5432) as conn:
        create_db(conn)
