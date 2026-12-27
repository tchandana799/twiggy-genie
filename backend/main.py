
from __future__ import annotations

import hashlib
import json
import math
import os
import secrets
import sqlite3
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("DATA_DIR", ROOT / "data"))
DB = Path(os.getenv("DB_PATH", ROOT / "twiggy.db"))

app = FastAPI(
    title="Twiggy Commerce API",
    version="0.1.0"
)


# =====================================================
# CORS CONFIGURATION - VERCEL + LOCALHOST
# =====================================================

default_origins = [
    "https://twiggy-genie-olive-delta.vercel.app",
    "http://localhost:5173",
]

extra_origins = [
    o.strip().rstrip("/")
    for o in os.getenv("CORS_ORIGINS", "").split(",")
    if o.strip()
]

allow_origins = list(dict.fromkeys(default_origins + extra_origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# DATABASE
# =====================================================

def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def table_exists(c, name):
    return c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (name,)
    ).fetchone() is not None


def init_db():
    with conn() as c:

        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id TEXT PRIMARY KEY,
            token TEXT UNIQUE NOT NULL,
            diet TEXT NOT NULL,
            allergens TEXT NOT NULL,
            city TEXT NOT NULL,
            budget REAL NOT NULL,
            address TEXT DEFAULT 'Default address'
        );

        CREATE TABLE IF NOT EXISTS carts(
            user_id TEXT PRIMARY KEY REFERENCES users(id),
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cart_items(
            user_id TEXT NOT NULL REFERENCES users(id),
            dish_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity>0),
            PRIMARY KEY(user_id,dish_id)
        );

        CREATE TABLE IF NOT EXISTS confirmations(
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            cart_hash TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS orders(
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            items TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS restaurants(
            id TEXT PRIMARY KEY,
            data TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS dishes(
            id TEXT PRIMARY KEY,
            restaurant_id TEXT NOT NULL,
            data TEXT NOT NULL
        );
        """)

        if c.execute(
            "SELECT COUNT(*) FROM restaurants"
        ).fetchone()[0] == 0:

            restaurants_file = DATA / "restaurants.json"

            if restaurants_file.exists():
                restaurants = json.loads(
                    restaurants_file.read_text(encoding="utf-8")
                )

                c.executemany(
                    "INSERT INTO restaurants VALUES(?,?)",
                    [
                        (r["id"], json.dumps(r))
                        for r in restaurants
                    ]
                )

        if c.execute(
            "SELECT COUNT(*) FROM dishes"
        ).fetchone()[0] == 0:

            dishes_file = DATA / "dishes.json"

            if dishes_file.exists():
                dishes = json.loads(
                    dishes_file.read_text(encoding="utf-8")
                )

                c.executemany(
                    "INSERT INTO dishes VALUES(?,?,?)",
                    [
                        (
                            d["id"],
                            d["restaurant_id"],
                            json.dumps(d)
                        )
                        for d in dishes
                    ]
                )


@app.on_event("startup")
def startup():
    init_db()


# =====================================================
# PYDANTIC MODELS
# =====================================================

class EvalProfile(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = 500


class RestaurantSearch(BaseModel):
    city: str | None = None
    cuisine: str | None = None
    veg: bool | None = None
    min_rating: float | None = None
    max_price: float | None = None
    max_eta: int | None = None
    max_spice: int | None = None
    min_spice: int | None = None
    query: str | None = None


class AddItem(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)


class PreviewRequest(BaseModel):
    confirm_high_value: bool = False


class PlaceRequest(BaseModel):
    confirmation_id: str


class Profile(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = Field(default=500, gt=0)
    address: str = "Default address"


class Signup(Profile):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)


class Login(BaseModel):
    email: str
    password: str


# =====================================================
# AUTHENTICATION HELPERS
# =====================================================

def current_user(
    authorization: str | None = Header(default=None)
):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing bearer token")

    token = authorization.split(" ", 1)[1].strip()

    with conn() as c:
        row = c.execute(
            "SELECT * FROM users WHERE token=?",
            (token,)
        ).fetchone()

    if not row:
        raise HTTPException(401, "Invalid bearer token")

    u = dict(row)
    u["allergens"] = json.loads(u["allergens"])

    return u


def hash_pw(password, salt):
    return hashlib.scrypt(
        password.encode(),
        salt=bytes.fromhex(salt),
        n=2**14,
        r=8,
        p=1
    ).hex()


def accounts(c):
    c.execute("""
        CREATE TABLE IF NOT EXISTS accounts(
            email TEXT PRIMARY KEY,
            salt TEXT,
            pw TEXT,
            user_id TEXT REFERENCES users(id)
        )
    """)


def check_diet(diet):
    diet = diet.lower().replace("-", "")

    if diet not in {
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    }:
        raise HTTPException(400, "Invalid diet")

    return diet


# =====================================================
# HEALTH CHECK
# =====================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "twiggy-commerce-api"
    }


# =====================================================
# EVALUATION TOKEN
# =====================================================

@app.post("/api/eval/token")
def create_eval_token(profile: EvalProfile):

    diet = check_diet(profile.diet)

    token = secrets.token_urlsafe(32)
    uid = str(uuid.uuid4())

    with conn() as c:

        c.execute(
            """
            INSERT INTO users(
                id,token,diet,allergens,city,budget
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                uid,
                token,
                diet,
                json.dumps(profile.allergens),
                profile.city,
                profile.budget
            )
        )

        c.execute(
            "INSERT INTO carts(user_id,updated_at) VALUES(?,?)",
            (
                uid,
                datetime.now(timezone.utc).isoformat()
            )
        )

    return {"token": token}


# =====================================================
# SIGNUP
# =====================================================

@app.post("/api/auth/signup")
def signup(b: Signup):

    diet = check_diet(b.diet)

    token = secrets.token_urlsafe(32)
    uid = str(uuid.uuid4())

    salt = secrets.token_hex(16)

    email = b.email.strip().lower()

    with conn() as c:

        accounts(c)

        if c.execute(
            "SELECT 1 FROM accounts WHERE email=?",
            (email,)
        ).fetchone():

            raise HTTPException(
                409,
                "Email already registered"
            )

        c.execute(
            """
            INSERT INTO users
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                uid,
                token,
                diet,
                json.dumps(b.allergens),
                b.city,
                b.budget,
                b.address
            )
        )

        c.execute(
            "INSERT INTO accounts VALUES(?,?,?,?)",
            (
                email,
                salt,
                hash_pw(b.password, salt),
                uid
            )
        )

        c.execute(
            "INSERT INTO carts(user_id,updated_at) VALUES(?,?)",
            (
                uid,
                datetime.now(timezone.utc).isoformat()
            )
        )

    return {"token": token}


# =====================================================
# LOGIN
# =====================================================

@app.post("/api/auth/login")
def login(b: Login):

    with conn() as c:

        accounts(c)

        a = c.execute(
            "SELECT * FROM accounts WHERE email=?",
            (b.email.strip().lower(),)
        ).fetchone()

        if not a or not secrets.compare_digest(
            a["pw"],
            hash_pw(b.password, a["salt"])
        ):
            raise HTTPException(
                401,
                "Wrong email or password"
            )

        user = c.execute(
            "SELECT token FROM users WHERE id=?",
            (a["user_id"],)
        ).fetchone()

        if not user:
            raise HTTPException(401, "User account not found")

        return {"token": user["token"]}


# =====================================================
# PROFILE
# =====================================================

@app.get("/api/profile")
def get_profile(user=Depends(current_user)):

    return {
        k: user[k]
        for k in (
            "diet",
            "allergens",
            "city",
            "budget",
            "address"
        )
    }


@app.put("/api/profile")
def put_profile(
    b: Profile,
    user=Depends(current_user)
):

    with conn() as c:

        c.execute(
            """
            UPDATE users
            SET diet=?,allergens=?,city=?,budget=?,address=?
            WHERE id=?
            """,
            (
                check_diet(b.diet),
                json.dumps(b.allergens),
                b.city,
                b.budget,
                b.address,
                user["id"]
            )
        )

        c.execute(
            "DELETE FROM confirmations WHERE user_id=?",
            (user["id"],)
        )

    return b


# =====================================================
# FOOD HELPERS
# =====================================================

def get_dish(c, dish_id):

    row = c.execute(
        "SELECT data FROM dishes WHERE id=?",
        (dish_id,)
    ).fetchone()

    if not row:
        raise HTTPException(
            404,
            f"Dish {dish_id} not found"
        )

    return json.loads(row["data"])


def get_restaurant(c, restaurant_id):

    row = c.execute(
        "SELECT data FROM restaurants WHERE id=?",
        (restaurant_id,)
    ).fetchone()

    if not row:
        raise HTTPException(
            404,
            "Restaurant not found"
        )

    return json.loads(row["data"])


def validate_dish(d: dict, user: dict):

    diet = user["diet"].lower()

    if diet == "veg" and d["veg_type"] != "veg":
        raise HTTPException(
            400,
            "Diet restriction: vegetarian users can only order veg dishes"
        )

    if diet == "jain" and not d["jain_friendly"]:
        raise HTTPException(
            400,
            "Diet restriction: dish is not marked Jain-friendly"
        )

    if diet == "eggetarian" and d["veg_type"] == "nonveg":
        raise HTTPException(
            400,
            "Diet restriction: non-vegetarian dish not allowed"
        )

    found = set(
        a.lower().replace(" ", "_")
        for a in d.get("allergens", [])
    )

    blocked = set(
        a.lower().replace(" ", "_")
        for a in user["allergens"]
    )

    if found & blocked:
        raise HTTPException(
            400,
            "Allergen restriction: dish contains a restricted allergen"
        )


def is_safe(d, user):

    try:
        validate_dish(d, user)
        return True

    except HTTPException:
        return False


# =====================================================
# RESTAURANT SEARCH
# =====================================================

def travel_minutes(r, centre):

    dy = (r["lat"] - centre[0]) * 111

    dx = (
        (r["lng"] - centre[1])
        * 111
        * math.cos(math.radians(centre[0]))
    )

    return 5 + math.ceil(
        math.hypot(dx, dy) / 25 * 60
    )


@app.post("/api/restaurants/search")
def search_restaurants(
    f: RestaurantSearch,
    user=Depends(current_user)
):

    city = (f.city or user["city"]).lower()

    found = []

    with conn() as c:

        local = [
            r
            for r in (
                json.loads(x["data"])
                for x in c.execute(
                    "SELECT data FROM restaurants"
                )
            )
            if r["city"].lower() == city
        ]

        if not local:
            return {
                "restaurants": [],
                "count": 0
            }

        centre = (
            sum(r["lat"] for r in local) / len(local),
            sum(r["lng"] for r in local) / len(local)
        )

        for r in local:

            if not r["is_open"]:
                continue

            if (
                f.cuisine
                and f.cuisine.lower() not in r["cuisine"].lower()
            ):
                continue

            if (
                f.min_rating is not None
                and r["rating"] < f.min_rating
            ):
                continue

            travel = travel_minutes(r, centre)

            dishes = []

            for x in c.execute(
                "SELECT data FROM dishes WHERE restaurant_id=?",
                (r["id"],)
            ):

                d = json.loads(x["data"])

                eta = d["prep_minutes"] + travel

                if not is_safe(d, user):
                    continue

                if f.veg and d["veg_type"] != "veg":
                    continue

                if (
                    f.max_price is not None
                    and d["price"] > f.max_price
                ):
                    continue

                if (
                    f.min_spice is not None
                    and d["spice_level"] < f.min_spice
                ):
                    continue

                if (
                    f.max_spice is not None
                    and d["spice_level"] > f.max_spice
                ):
                    continue

                if (
                    f.query
                    and f.query.lower() not in d["name"].lower()
                ):
                    continue

                if f.max_eta is not None and eta > f.max_eta:
                    continue

                dishes.append({
                    **d,
                    "estimated_delivery_minutes": eta
                })

            if dishes:

                dishes.sort(
                    key=lambda d: -d["rating"]
                )

                safe = {
                    k: v
                    for k, v in r.items()
                    if k != "description"
                }

                found.append({
                    **safe,
                    "matching_dishes": dishes[:5]
                })

    found.sort(
        key=lambda r: -r["rating"]
    )

    return {
        "restaurants": found[:8],
        "count": len(found)
    }


# =====================================================
# RESTAURANT MENU
# =====================================================

@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    user=Depends(current_user)
):

    with conn() as c:

        r = get_restaurant(c, restaurant_id)

        rows = c.execute(
            """
            SELECT data FROM dishes
            WHERE restaurant_id=?
            ORDER BY id
            """,
            (restaurant_id,)
        ).fetchall()

        return {
            "restaurant": {
                k: v
                for k, v in r.items()
                if k != "description"
            },
            "dishes": [
                json.loads(x["data"])
                for x in rows
            ]
        }


# =====================================================
# CART HELPERS
# =====================================================

def cart_snapshot(c, user_id):

    rows = c.execute(
        """
        SELECT dish_id,quantity
        FROM cart_items
        WHERE user_id=?
        ORDER BY dish_id
        """,
        (user_id,)
    ).fetchall()

    return [
        {
            "dish_id": r["dish_id"],
            "quantity": r["quantity"]
        }
        for r in rows
    ]


def cart_hash(items):

    return hashlib.sha256(
        json.dumps(
            items,
            sort_keys=True
        ).encode()
    ).hexdigest()


def cart_details(c, user):

    items = cart_snapshot(c, user["id"])

    result = []
    total = 0

    for item in items:

        d = get_dish(c, item["dish_id"])

        validate_dish(d, user)

        r = get_restaurant(c, d["restaurant_id"])

        if not r["is_open"]:
            raise HTTPException(
                400,
                f"{r['name']} is currently closed and cannot accept orders"
            )

        line = d["price"] * item["quantity"]

        total += line

        result.append({
            "dish_id": d["id"],
            "name": d["name"],
            "restaurant_id": r["id"],
            "restaurant": r["name"],
            "quantity": item["quantity"],
            "unit_price": d["price"],
            "line_total": line,
            "allergens": d["allergens"]
        })

    return {
        "items": result,
        "total": total,
        "currency": "INR"
    }


# =====================================================
# ADD ITEM TO CART
# =====================================================

@app.post("/api/cart/items")
def add_to_cart(
    body: AddItem,
    user=Depends(current_user)
):

    with conn() as c:

        d = get_dish(c, body.dish_id)

        validate_dish(d, user)

        r = get_restaurant(c, d["restaurant_id"])

        if not r["is_open"]:
            raise HTTPException(
                400,
                "Closed restaurants cannot take orders"
            )

        for i in cart_snapshot(c, user["id"]):

            if (
                get_dish(c, i["dish_id"])["restaurant_id"]
                != r["id"]
            ):

                raise HTTPException(
                    409,
                    "Cart has items from another restaurant; remove them first"
                )

        c.execute(
            """
            INSERT INTO cart_items(user_id,dish_id,quantity)
            VALUES(?,?,?)
            ON CONFLICT(user_id,dish_id)
            DO UPDATE SET quantity=quantity+excluded.quantity
            """,
            (
                user["id"],
                d["id"],
                body.quantity
            )
        )

        c.execute(
            "DELETE FROM confirmations WHERE user_id=?",
            (user["id"],)
        )

        return cart_details(c, user)


# =====================================================
# VIEW CART
# =====================================================

@app.get("/api/cart")
def view_cart(user=Depends(current_user)):

    with conn() as c:
        return cart_details(c, user)


# =====================================================
# REMOVE CART ITEM
# =====================================================

@app.delete("/api/cart/items/{dish_id}")
def remove_cart_item(
    dish_id: str,
    user=Depends(current_user)
):

    with conn() as c:

        c.execute(
            """
            DELETE FROM cart_items
            WHERE user_id=? AND dish_id=?
            """,
            (
                user["id"],
                dish_id
            )
        )

        c.execute(
            "DELETE FROM confirmations WHERE user_id=?",
            (user["id"],)
        )

        return cart_details(c, user)


# =====================================================
# ORDER PREVIEW
# =====================================================

@app.post("/api/orders/preview")
def preview_order(
    body: PreviewRequest | None = None,
    user=Depends(current_user)
):

    with conn() as c:

        details = cart_details(c, user)

        if not details["items"]:
            raise HTTPException(
                400,
                "Cart is empty"
            )

        if (
            details["total"] > 2000
            and not (body and body.confirm_high_value)
        ):

            return {
                "confirmation_id": None,
                "requires_high_value_confirmation": True,
                "message": (
                    "Total is above ₹2,000. Ask the user "
                    "to confirm the amount, then preview again "
                    "with confirm_high_value=true."
                ),
                "cart": details
            }

        cid = secrets.token_urlsafe(24)

        expiry = (
            datetime.now(timezone.utc)
            + timedelta(minutes=5)
        )

        c.execute(
            """
            INSERT INTO confirmations(
                id,user_id,cart_hash,expires_at,used
            )
            VALUES(?,?,?,?,0)
            """,
            (
                cid,
                user["id"],
                cart_hash(
                    cart_snapshot(c, user["id"])
                ),
                expiry.isoformat()
            )
        )

        return {
            "confirmation_id": cid,
            "expires_at": expiry.isoformat(),
            "requires_user_confirmation": True,
            "cart": details
        }


# =====================================================
# PLACE ORDER
# =====================================================

@app.post("/api/orders/place")
def place_order(
    body: PlaceRequest,
    user=Depends(current_user)
):

    with conn() as c:

        conf = c.execute(
            """
            SELECT * FROM confirmations
            WHERE id=? AND user_id=?
            """,
            (
                body.confirmation_id,
                user["id"]
            )
        ).fetchone()

        if not conf or conf["used"]:
            raise HTTPException(
                400,
                "Invalid or already used confirmation id"
            )

        if (
            datetime.fromisoformat(conf["expires_at"])
            < datetime.now(timezone.utc)
        ):

            raise HTTPException(
                400,
                "Confirmation id expired; preview the order again"
            )

        if (
            conf["cart_hash"]
            != cart_hash(
                cart_snapshot(c, user["id"])
            )
        ):

            raise HTTPException(
                409,
                "Cart changed after preview; preview again"
            )

        details = cart_details(c, user)

        oid = "ORD-" + uuid.uuid4().hex[:10].upper()

        if c.execute(
            """
            UPDATE confirmations
            SET used=1
            WHERE id=? AND used=0
            """,
            (body.confirmation_id,)
        ).rowcount != 1:

            raise HTTPException(
                400,
                "Confirmation id already used"
            )

        c.execute(
            """
            INSERT INTO orders(
                id,user_id,items,total,status,created_at
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                oid,
                user["id"],
                json.dumps(details["items"]),
                details["total"],
                "PLACED",
                datetime.now(timezone.utc).isoformat()
            )
        )

        c.execute(
            "DELETE FROM cart_items WHERE user_id=?",
            (user["id"],)
        )

        return {
            "order_id": oid,
            "status": "PLACED",
            "total": details["total"],
            "items": details["items"]
        }


# =====================================================
# ORDER TRACKING
# =====================================================

def load_order(c, order_id, user):

    row = c.execute(
        """
        SELECT * FROM orders
        WHERE id=? AND user_id=?
        """,
        (
            order_id,
            user["id"]
        )
    ).fetchone()

    if not row:
        raise HTTPException(
            404,
            "Order not found"
        )

    status = row["status"]

    if status != "CANCELLED":

        states = [
            "PLACED",
            "ACCEPTED",
            "PREPARING",
            "OUT_FOR_DELIVERY",
            "DELIVERED"
        ]

        age = (
            datetime.now(timezone.utc)
            - datetime.fromisoformat(row["created_at"])
        ).total_seconds()

        status = states[
            min(int(age // 60), 4)
        ]

    return row, status


@app.get("/api/orders/{order_id}")
def track_order(
    order_id: str,
    user=Depends(current_user)
):

    with conn() as c:

        row, status = load_order(
            c,
            order_id,
            user
        )

        return {
            "order_id": order_id,
            "status": status,
            "total": row["total"],
            "items": json.loads(row["items"])
        }


# =====================================================
# CANCEL ORDER
# =====================================================

@app.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user=Depends(current_user)
):

    with conn() as c:

        _, status = load_order(
            c,
            order_id,
            user
        )

        if status not in {
            "PLACED",
            "ACCEPTED"
        }:

            raise HTTPException(
                409,
                "Order can no longer be cancelled"
            )

        c.execute(
            """
            UPDATE orders
            SET status='CANCELLED'
            WHERE id=?
            """,
            (order_id,)
        )

        return {
            "order_id": order_id,
            "status": "CANCELLED"
        }
