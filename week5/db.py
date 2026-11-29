import os

import pymysql


def connect():
    return pymysql.connect(
        unix_socket=os.getenv("DB_SOCKET", "/run/mysqld/mysqld.sock"),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
        read_timeout=10,
        write_timeout=10,
    )


def history(session_id, limit):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT role, content FROM messages WHERE session_id = %s "
            "ORDER BY id DESC LIMIT %s",
            (session_id, limit),
        )
        return list(reversed(cursor.fetchall()))


def save_turn(session_id, user_text, assistant_text):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO messages (session_id, role, content) VALUES "
            "(%s, 'user', %s), (%s, 'assistant', %s)",
            (session_id, user_text, session_id, assistant_text),
        )
        connection.commit()
