import os
import sqlite3
from contextlib import contextmanager

from rich.pretty import pprint

DB_PATH = os.getenv("KINDCHESS_DB", "kindchess.db")


@contextmanager
def get_con():
    con = sqlite3.connect(DB_PATH)
    try:
        with con:  # commits, or rolls back on an exception
            yield con
    finally:
        con.close()


class LiveGames:
    """
    The Redis commands this app uses for games in progress, on SQLite. The web API and the
    websocket server share the file. As from Redis, values come back as strings.
    """

    def hset(self, name: str, mapping: dict) -> None:
        with get_con() as con:
            con.executemany(
                "insert or replace into live_hashes (name, field, value) values (?, ?, ?)",
                [(name, field, value) for field, value in mapping.items()],
            )

    def hgetall(self, name: str) -> dict[str, str]:
        with get_con() as con:
            return dict(
                con.execute("select field, value from live_hashes where name = ?", (name,))
            )

    def lpush(self, name: str, *values: str) -> None:
        with get_con() as con:
            con.executemany(
                "insert into live_lists (name, value) values (?, ?)",
                [(name, value) for value in values],
            )

    def lrange(self, name: str, start: int, end: int) -> list[str]:
        with get_con() as con:
            rows = con.execute(
                "select value from live_lists where name = ? order by id desc", (name,)
            ).fetchall()
        return [value for (value,) in rows][start : None if end == -1 else end + 1]

    def lpos(self, name: str, value: str) -> int | None:
        values = self.lrange(name, 0, -1)
        return values.index(value) if value in values else None

    def lrem(self, name: str, count: int, value: str) -> None:
        """`count` must be positive: removes that many, newest first"""
        with get_con() as con:
            con.execute(
                "delete from live_lists where id in (select id from live_lists"
                " where name = ? and value = ? order by id desc limit ?)",
                (name, value, count),
            )

    def sadd(self, name: str, value: str) -> None:
        with get_con() as con:
            con.execute("insert or ignore into live_sets (name, value) values (?, ?)", (name, value))

    def sismember(self, name: str, value: str) -> bool:
        with get_con() as con:
            row = con.execute(
                "select 1 from live_sets where name = ? and value = ?", (name, value)
            ).fetchone()
        return row is not None

    def delete(self, name: str) -> None:
        with get_con() as con:
            for table in ("live_hashes", "live_lists", "live_sets"):
                con.execute(f"delete from {table} where name = ?", (name,))


r = LiveGames()


def create_live_games_tables() -> None:
    with get_con() as con:
        con.executescript(
            """
            create table if not exists live_hashes
                (name text, field text, value text, primary key (name, field));
            create table if not exists live_lists
                (id integer primary key, name text, value text);
            create index if not exists live_lists_name on live_lists (name);
            create table if not exists live_sets
                (name text, value text, primary key (name, value));
            """
        )


def create_completed_games_table() -> None:
    q = (
        "create table if not exists games ("
        "uid varchar, "
        "moves varchar, "
        "half_moves integer, "
        "white_can_castle_kingside integer, "
        "black_can_castle_queenside integer, "
        "black_can_castle_kingside integer, "
        "white_can_castle_queenside integer, "
        "turn integer, "
        "half_moves_since_last_capture integer, "
        "en_passant_square varchar, "
        "its_check integer, "
        "checkmate integer, "
        "stalemate integer, "
        "abandoned integer, "
        "resigned integer, "
        "draw integer, "
        "winner integer"
        ")"
    )
    pprint(q)
    with get_con() as con:
        con.execute(q)


def truncate_completed_games_table() -> None:
    with get_con() as con:
        con.execute("delete from games")
