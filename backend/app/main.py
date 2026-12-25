from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .ahp import PRIORITY_METHODS, solve
from .data import CRITERIA, PRODUCTS

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "techselect_ahp.db"
FRONTEND_DIR = BASE_DIR / "frontend"
SESSION_HOURS = 12
USERNAME_PATTERN = r"^[A-Za-z0-9_.-]{3,32}$"


@contextmanager
def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def password_hash(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return salt.hex() + "$" + digest.hex()


def verify_password(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        return secrets.compare_digest(
            password_hash(password, bytes.fromhex(salt_hex)).split("$", 1)[1], digest_hex
        )
    except (ValueError, TypeError):
        return False


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, display_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user')""")
        con.execute("""CREATE TABLE IF NOT EXISTS sessions(
            token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL,
            price INTEGER NOT NULL, details_json TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS selections(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            budget INTEGER NOT NULL, method TEXT NOT NULL,
            top_name TEXT NOT NULL, top_price INTEGER NOT NULL,
            score REAL NOT NULL, cr REAL NOT NULL, result_json TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id))""")

        for username, password, display, role in (
            ("user1", "User123!", "Пользователь 1", "admin"),
            ("user2", "User456!", "Пользователь 2", "user"),
        ):
            if not con.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
                con.execute(
                    "INSERT INTO users(username,password_hash,display_name,role) VALUES(?,?,?,?)",
                    (username, password_hash(password), display, role),
                )

        for p in PRODUCTS:
            if not con.execute("SELECT id FROM products WHERE id=?", (p["id"],)).fetchone():
                con.execute(
                    "INSERT INTO products(id,name,price,details_json) VALUES(?,?,?,?)",
                    (p["id"], p["name"], p["price"], json.dumps(p, ensure_ascii=False)),
                )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="TechSelect — подбор конфигурации ПК методом AHP",
              version="3.0.0", lifespan=lifespan)


# ---------- схемы ----------
class LoginRequest(BaseModel):
    username: str
    password: str


class Comparison(BaseModel):
    i: int
    j: int
    value: float


class RecommendRequest(BaseModel):
    budget: int = Field(ge=1)
    comparisons: list[Comparison]
    method: str = "eigenvector"


class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    price: int = Field(ge=1, le=10_000_000)
    cpu: str = Field(min_length=2, max_length=120)
    gpu: str = Field(min_length=2, max_length=120)
    ram_gb: int = Field(ge=1, le=1024)
    ssd_gb: int = Field(ge=1, le=65536)
    power_w: int = Field(ge=0, le=10000)
    scores: list[int] = Field(min_length=6, max_length=6)


class UserCreate(BaseModel):
    username: str = Field(pattern=USERNAME_PATTERN)
    display_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=6, max_length=128)
    role: str = "user"


class UserUpdate(BaseModel):
    username: Optional[str] = Field(default=None, pattern=USERNAME_PATTERN)
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    role: Optional[str] = None


# ---------- авторизация ----------
def current_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    token = authorization[7:]
    with db() as con:
        row = con.execute(
            "SELECT u.id,u.username,u.display_name,u.role,s.expires_at "
            "FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?",
            (token,),
        ).fetchone()
    if not row or datetime.fromisoformat(row["expires_at"]) < datetime.utcnow():
        raise HTTPException(status_code=401, detail="Сессия истекла. Войдите снова.")
    return {"id": row["id"], "username": row["username"],
            "display_name": row["display_name"], "role": row["role"], "token": token}


def admin_user(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ разрешён только администратору")
    return user


def read_products():
    with db() as con:
        rows = con.execute("SELECT id,name,price,details_json FROM products ORDER BY id").fetchall()
    result = []
    for row in rows:
        item = json.loads(row["details_json"])
        item.update({"id": row["id"], "name": row["name"], "price": row["price"]})
        result.append(item)
    return result


# ---------- страницы ----------
@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/admin")
def admin_page():
    return FileResponse(FRONTEND_DIR / "admin.html")


# ---------- сессии ----------
@app.post("/api/login")
def login(payload: LoginRequest):
    with db() as con:
        user = con.execute("SELECT * FROM users WHERE username=?", (payload.username,)).fetchone()
        if not user or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Неверный логин или пароль")
        token = secrets.token_urlsafe(36)
        expires = datetime.utcnow() + timedelta(hours=SESSION_HOURS)
        con.execute("INSERT INTO sessions(token,user_id,expires_at) VALUES(?,?,?)",
                    (token, user["id"], expires.isoformat()))
    return {"token": token, "username": user["username"],
            "display_name": user["display_name"], "role": user["role"]}


@app.get("/api/me")
def me(user=Depends(current_user)):
    return {k: user[k] for k in ("id", "username", "display_name", "role")}


@app.post("/api/logout")
def logout(user=Depends(current_user)):
    with db() as con:
        con.execute("DELETE FROM sessions WHERE token=?", (user["token"],))
    return {"ok": True}


@app.get("/api/catalog")
def catalog(user=Depends(current_user)):
    return {"products": read_products(), "criteria": CRITERIA, "methods": list(PRIORITY_METHODS)}


# ---------- ПОДБОР (AHP) ----------
@app.post("/api/recommend")
def recommend(payload: RecommendRequest, user=Depends(current_user)):
    products = read_products()
    # Бюджет — жёсткое ограничение: формируем множество допустимых альтернатив.
    allowed = [p for p in products if p["price"] <= payload.budget]
    if len(allowed) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"В бюджете {payload.budget:,} ₽ доступно конфигураций: {len(allowed)}. "
                   "Для попарного сравнения нужно минимум две — увеличьте бюджет.".replace(",", " "),
        )
    try:
        report = solve(allowed, [c.model_dump() for c in payload.comparisons],
                       CRITERIA, payload.method)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    order = sorted(range(len(allowed)), key=lambda i: report["ranks"][i])
    alternatives = [{
        **allowed[i],
        "rank": report["ranks"][i],
        "priority": report["global_priorities"][i],
        "local": report["score_matrix"][i],
    } for i in order]
    best = alternatives[0]

    result = {
        "budget": payload.budget,
        "method": report["method"],
        "criteria": [{"name": name, "weight": report["criteria_weights"][j]}
                     for j, name in enumerate(CRITERIA)],
        "consistency": report["criteria_consistency"],
        "criteria_matrix": report["criteria_matrix"],
        "alternatives_consistency": report["alternatives_consistency"],
        "alternatives_matrices": report["alternatives_matrices"],
        "alternatives": alternatives,
        "best": best,
    }

    with db() as con:
        cur = con.execute(
            "INSERT INTO selections(user_id,budget,method,top_name,top_price,score,cr,result_json) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (user["id"], payload.budget, report["method"], best["name"], best["price"],
             best["priority"], report["criteria_consistency"]["cr"],
             json.dumps(result, ensure_ascii=False)),
        )
        selection_id = cur.lastrowid

    return {"selection_id": selection_id, **result}


@app.get("/api/history")
def history(user=Depends(current_user)):
    with db() as con:
        rows = con.execute(
            "SELECT id,budget,method,top_name,top_price,score,cr,created_at "
            "FROM selections WHERE user_id=? ORDER BY id DESC LIMIT 10",
            (user["id"],),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/history/{selection_id}")
def history_item(selection_id: int, user=Depends(current_user)):
    with db() as con:
        row = con.execute("SELECT result_json FROM selections WHERE id=? AND user_id=?",
                          (selection_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Подбор не найден")
    return {"selection_id": selection_id, **json.loads(row["result_json"])}


# ---------- каталог (администрирование) ----------
def _validate_product(payload: ProductInput):
    if any(not 1 <= x <= 9 for x in payload.scores):
        raise HTTPException(status_code=400, detail="Оценки по критериям — целые числа от 1 до 9")


@app.post("/api/products")
def create_product(payload: ProductInput, user=Depends(admin_user)):
    _validate_product(payload)
    with db() as con:
        new_id = con.execute("SELECT COALESCE(MAX(id),0)+1 FROM products").fetchone()[0]
        item = {"id": new_id, **payload.model_dump()}
        con.execute("INSERT INTO products(id,name,price,details_json) VALUES(?,?,?,?)",
                    (new_id, item["name"], item["price"], json.dumps(item, ensure_ascii=False)))
    return item


@app.put("/api/products/{product_id}")
def update_product(product_id: int, payload: ProductInput, user=Depends(admin_user)):
    _validate_product(payload)
    with db() as con:
        if not con.execute("SELECT id FROM products WHERE id=?", (product_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Конфигурация не найдена")
        item = {"id": product_id, **payload.model_dump()}
        con.execute("UPDATE products SET name=?,price=?,details_json=? WHERE id=?",
                    (item["name"], item["price"], json.dumps(item, ensure_ascii=False), product_id))
    return item


@app.delete("/api/products/{product_id}")
def delete_product(product_id: int, user=Depends(admin_user)):
    with db() as con:
        cur = con.execute("DELETE FROM products WHERE id=?", (product_id,))
    if not cur.rowcount:
        raise HTTPException(status_code=404, detail="Конфигурация не найдена")
    return {"ok": True}


# ---------- пользователи (администрирование) ----------
@app.get("/api/users")
def list_users(user=Depends(admin_user)):
    with db() as con:
        rows = con.execute(
            "SELECT u.id,u.username,u.display_name,u.role,"
            "(SELECT COUNT(*) FROM selections s WHERE s.user_id=u.id) AS selections_count "
            "FROM users u ORDER BY u.id"
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/users")
def create_user(payload: UserCreate, user=Depends(admin_user)):
    if payload.role not in ("user", "admin"):
        raise HTTPException(status_code=400, detail="Роль должна быть user или admin")
    with db() as con:
        if con.execute("SELECT id FROM users WHERE username=?", (payload.username,)).fetchone():
            raise HTTPException(status_code=409, detail="Логин уже занят")
        cur = con.execute(
            "INSERT INTO users(username,password_hash,display_name,role) VALUES(?,?,?,?)",
            (payload.username, password_hash(payload.password), payload.display_name, payload.role),
        )
    return {"id": cur.lastrowid, "username": payload.username,
            "display_name": payload.display_name, "role": payload.role, "selections_count": 0}


@app.put("/api/users/{user_id}")
def update_user(user_id: int, payload: UserUpdate, user=Depends(admin_user)):
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        fields, params = [], []
        if payload.username is not None and payload.username != row["username"]:
            if con.execute("SELECT id FROM users WHERE username=? AND id<>?",
                           (payload.username, user_id)).fetchone():
                raise HTTPException(status_code=409, detail="Логин уже занят")
            fields.append("username=?"); params.append(payload.username)
        if payload.display_name is not None:
            fields.append("display_name=?"); params.append(payload.display_name)
        if payload.role is not None and payload.role != row["role"]:
            if payload.role not in ("user", "admin"):
                raise HTTPException(status_code=400, detail="Роль должна быть user или admin")
            if user_id == user["id"]:
                raise HTTPException(status_code=400, detail="Нельзя изменить собственную роль")
            if row["role"] == "admin" and payload.role == "user":
                admins = con.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
                if admins <= 1:
                    raise HTTPException(status_code=400,
                                        detail="В системе должен остаться хотя бы один администратор")
            fields.append("role=?"); params.append(payload.role)
        if payload.password:
            fields.append("password_hash=?"); params.append(password_hash(payload.password))
        con.execute("DELETE FROM sessions WHERE user_id=? AND token<>?", (user_id, user["token"]))
        if fields:
            params.append(user_id)
            con.execute(f"UPDATE users SET {','.join(fields)} WHERE id=?", params)
        updated = con.execute(
            "SELECT u.id,u.username,u.display_name,u.role,"
            "(SELECT COUNT(*) FROM selections s WHERE s.user_id=u.id) AS selections_count "
            "FROM users u WHERE u.id=?", (user_id,),
        ).fetchone()
    return dict(updated)


@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, user=Depends(admin_user)):
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Нельзя удалить собственную учётную запись")
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        if row["role"] == "admin":
            admins = con.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
            if admins <= 1:
                raise HTTPException(status_code=400, detail="Нельзя удалить последнего администратора")
        con.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        con.execute("DELETE FROM selections WHERE user_id=?", (user_id,))
        con.execute("DELETE FROM users WHERE id=?", (user_id,))
    return {"ok": True}