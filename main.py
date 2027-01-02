import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import ssl
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import List, Optional
from urllib.parse import quote

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import psycopg
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
# Supabase Postgres bağlantı linki (Vercel Environment Variables-da DATABASE_URL).
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
R2_ACCOUNT_ID = os.environ.get("R2_ACCOUNT_ID", "").strip()
R2_ACCESS_KEY_ID = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
R2_SECRET_ACCESS_KEY = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
R2_BUCKET = os.environ.get("R2_BUCKET", "").strip()
R2_PUBLIC_URL = os.environ.get("R2_PUBLIC_URL", "").strip().rstrip("/")
STORAGE_ENABLED = bool(
    R2_ACCOUNT_ID and R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY
    and R2_BUCKET and R2_PUBLIC_URL
)
SESSION_DAYS = 14
GMAIL_USER = os.environ.get("GMAIL_USER", "elfashop2026@gmail.com").strip()
GMAIL_APP_PASSWORD = "".join(os.environ.get("GMAIL_APP_PASSWORD", "").split())

app = FastAPI(title="ELFA API")

# ---------------------------------------------------------------
# Sabit siyahılar
# ---------------------------------------------------------------
CATEGORIES = [
    "Geyim", "Ayaqqabı", "Çanta", "Kosmetika",
    "Ətir", "Aksesuar", "Saat", "Eynək", "Digər",
]
GENDERS = ["Qadın", "Kişi", "Uniseks", "Qız", "Oğlan"]
KID_GENDERS = ("Qız", "Oğlan")
AGE_GROUPS = ["0-1", "1-3", "4-6", "7-9", "10-12", "13-15", "16-17"]
CLOTHING_SIZES = ["XS", "S", "M", "L", "XL", "XXL"]
SHOE_SIZES = [str(n) for n in range(36, 46)]
COLORS = [
    "Qara", "Ağ", "Qırmızı", "Mavi", "Yaşıl", "Sarı",
    "Çəhrayı", "Boz", "Qəhvəyi", "Bej",
    "Lacivərd", "Meşə yaşılı", "Narıncı", "Parlaq qızılı", "Metal qızıl", "Nanə-firuzəyi",
    "Rəngarəng", "Digər",
]
SIZE_CLASSES = ["Kiçik", "Orta", "Böyük"]
SELLER_CATEGORIES = [
    "Qadın", "Kişi", "Ana & Uşaq", "Ev & Yaşayış",
    "Kosmetika", "Elektronika", "Digər",
]

SELLER_NEW_COLUMNS = [
    ("logo_url", "TEXT NOT NULL DEFAULT ''"),
    ("whatsapp", "TEXT NOT NULL DEFAULT ''"),
    ("instagram", "TEXT NOT NULL DEFAULT ''"),
    ("tiktok", "TEXT NOT NULL DEFAULT ''"),
    ("address", "TEXT NOT NULL DEFAULT ''"),
    ("home_slots", "INTEGER NOT NULL DEFAULT 0"),
    ("home_all", "INTEGER NOT NULL DEFAULT 0"),
    ("delivery", "INTEGER NOT NULL DEFAULT 0"),
]
PRODUCT_NEW_COLUMNS = [
    ("on_home", "INTEGER NOT NULL DEFAULT 0"),
    ("video_url", "TEXT NOT NULL DEFAULT ''"),
    ("category", "TEXT NOT NULL DEFAULT ''"),
    ("brand", "TEXT NOT NULL DEFAULT ''"),
    ("gender", "TEXT NOT NULL DEFAULT ''"),
    ("age_group", "TEXT NOT NULL DEFAULT ''"),
    ("sizes", "TEXT NOT NULL DEFAULT ''"),
    ("color", "TEXT NOT NULL DEFAULT ''"),
    ("size_class", "TEXT NOT NULL DEFAULT ''"),
    ("dimensions", "TEXT NOT NULL DEFAULT ''"),
    ("material", "TEXT NOT NULL DEFAULT ''"),
    ("images", "TEXT NOT NULL DEFAULT ''"),
    ("department", "TEXT NOT NULL DEFAULT ''"),
    ("subcategory", "TEXT NOT NULL DEFAULT ''"),
    ("old_price", "DOUBLE PRECISION NOT NULL DEFAULT 0"),
    ("variants", "TEXT NOT NULL DEFAULT ''"),
    ("colors", "TEXT NOT NULL DEFAULT ''"),
    ("size_stock", "TEXT NOT NULL DEFAULT ''"),
    ("name_bold", "INTEGER NOT NULL DEFAULT 0"),
]


# ---------------------------------------------------------------
# Verilənlər bazası
# ---------------------------------------------------------------
class Row:
    """Row kimi: həm ad (r["x"]), həm də sıra nömrəsi (r[0]) ilə oxunur."""

    __slots__ = ("_names", "_values")

    def __init__(self, names, values):
        self._names = names
        self._values = values

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        try:
            return self._values[self._names.index(key)]
        except ValueError:
            raise KeyError(key)

    def keys(self):
        return list(self._names)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)


def _row_factory(cursor):
    names = [c.name for c in (cursor.description or [])]
    return lambda values: Row(names, values)


class Conn:
    """Kodun qalan hissəsi dəyişməsin deyə '?' işarələrini Postgres-in '%s' formasına çevirir."""

    def __init__(self, raw):
        self._raw = raw

    def execute(self, sql: str, args=()):
        return self._raw.execute(sql.replace("?", "%s"), tuple(args) if args else None)


_READY = False


@contextmanager
def db(_init: bool = True):
    global _READY
    if _init and not _READY:
        init_db()
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL təyin edilməyib (Vercel > Settings > Environment Variables)")
    raw = psycopg.connect(
        DATABASE_URL,
        row_factory=_row_factory,
        prepare_threshold=None,  # Supabase "Transaction pooler" hazırlanmış sorğuları dəstəkləmir
        connect_timeout=10,
    )
    try:
        yield Conn(raw)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def ensure_columns(con, table: str, columns):
    existing = {
        r["column_name"]
        for r in con.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = ?",
            (table,),
        )
    }
    for name, ddl in columns:
        if name not in existing:
            con.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {name} {ddl}")


SCHEMA_SQL = [
    """CREATE TABLE IF NOT EXISTS sellers (
        id BIGSERIAL PRIMARY KEY,
        store_name TEXT NOT NULL,
        owner_name TEXT NOT NULL,
        category TEXT NOT NULL,
        phone TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        city TEXT DEFAULT '',
        about TEXT DEFAULT '',
        pw_salt TEXT NOT NULL,
        pw_hash TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY,
        seller_id BIGINT NOT NULL REFERENCES sellers(id) ON DELETE CASCADE,
        expires_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS products (
        id BIGSERIAL PRIMARY KEY,
        seller_id BIGINT NOT NULL REFERENCES sellers(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        price DOUBLE PRECISION NOT NULL,
        stock INTEGER NOT NULL,
        image_url TEXT DEFAULT '',
        description TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_products_seller ON products(seller_id)",
    """CREATE TABLE IF NOT EXISTS images (
        id BIGSERIAL PRIMARY KEY,
        seller_id BIGINT NOT NULL REFERENCES sellers(id) ON DELETE CASCADE,
        mime TEXT NOT NULL,
        data BYTEA NOT NULL,
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS category_cover (
        sub_key TEXT PRIMARY KEY,
        product_id BIGINT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS customers (
        id BIGSERIAL PRIMARY KEY,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        phone TEXT NOT NULL DEFAULT '',
        pw_salt TEXT NOT NULL,
        pw_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS customer_sessions (
        token_hash TEXT PRIMARY KEY,
        customer_id BIGINT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
        expires_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS customer_favorites (
        customer_id BIGINT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
        product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL,
        PRIMARY KEY (customer_id, product_id)
    )""",
    # qeydiyyatlı müştərinin məhsula verdiyi 1-5 ulduz (hər müştəri bir məhsula bir qiymət)
    """CREATE TABLE IF NOT EXISTS product_ratings (
        customer_id BIGINT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
        product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
        stars INTEGER NOT NULL CHECK (stars BETWEEN 1 AND 5),
        created_at TEXT NOT NULL,
        PRIMARY KEY (customer_id, product_id)
    )""",
    "CREATE INDEX IF NOT EXISTS product_ratings_product ON product_ratings (product_id)",
    """CREATE TABLE IF NOT EXISTS email_codes (
        email TEXT PRIMARY KEY,
        code_hash TEXT NOT NULL,
        expires_at TEXT NOT NULL,
        sent_at TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS site_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""",
    # müştərinin "Satıcıya yaz" / zəng düymələrinə basması (yalnız admin görür)
    """CREATE TABLE IF NOT EXISTS contact_clicks (
        seller_id BIGINT NOT NULL,
        kind TEXT NOT NULL,
        visitor TEXT NOT NULL,
        at DOUBLE PRECISION NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS contact_clicks_seller ON contact_clicks (seller_id, visitor, at)",
    """CREATE TABLE IF NOT EXISTS auth_fails (
        k TEXT NOT NULL,
        at DOUBLE PRECISION NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS auth_fails_k_at ON auth_fails (k, at)",
]

APP_TABLES = (
    "sellers", "sessions", "products", "images", "category_cover",
    "customers", "customer_sessions", "customer_favorites", "email_codes",
    "site_settings", "auth_fails", "contact_clicks", "product_ratings",
)


def init_db():
    """Cədvəlləri yaradır və çatışmayan sütunları əlavə edir. Təkrar işə düşməsi zərərsizdir."""
    global _READY
    with db(_init=False) as con:
        con.execute("SELECT pg_advisory_xact_lock(7353001)")
        for stmt in SCHEMA_SQL:
            con.execute(stmt)
        ensure_columns(con, "sellers", SELLER_NEW_COLUMNS)
        ensure_columns(con, "products", PRODUCT_NEW_COLUMNS)
        # Köhnə sxemdə qiymət 'real' (float4) idi: 12.99 -> 12.9899997 kimi görünməsin
        con.execute(
            """DO $$ BEGIN
                 IF (SELECT data_type FROM information_schema.columns
                     WHERE table_schema = 'public' AND table_name = 'products'
                       AND column_name = 'price') = 'real' THEN
                   ALTER TABLE products ALTER COLUMN price TYPE DOUBLE PRECISION;
                 END IF;
               END $$"""
        )
        # Supabase-in açıq API-si (anon açar) bu cədvəllərə toxuna bilməsin: RLS açıq, siyasət yoxdur.
        # Server 'postgres' rolu ilə qoşulur və RLS-ni keçir.
        open_tables = [
            r["tablename"]
            for r in con.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND NOT rowsecurity"
            )
            if r["tablename"] in APP_TABLES
        ]
        for t in open_tables:
            con.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
    _READY = True


# ---------------------------------------------------------------
# Köməkçi funksiyalar
# ---------------------------------------------------------------
def now() -> datetime:
    return datetime.now(timezone.utc)


PW_ITERS = 600_000  # OWASP tövsiyəsi (PBKDF2-HMAC-SHA256)
LEGACY_ITERS = 200_000  # köhnə hash-lər (prefikssiz) bu say ilə yaradılıb


def hash_password(password: str, salt: Optional[str] = None):
    """Yeni format: '<dövr>$<hex>'. Duz təsadüfidir."""
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), PW_ITERS)
    return salt, f"{PW_ITERS}${h.hex()}"


def verify_password(password: str, salt: str, stored: str):
    """(düzgündür, yenilənməlidir) qaytarır. Köhnə (prefikssiz) hash-ləri də qəbul edir."""
    if "$" in stored:
        iters_s, hex_h = stored.split("$", 1)
        iters = int(iters_s)
    else:
        iters, hex_h = LEGACY_ITERS, stored
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iters).hex()
    return hmac.compare_digest(h, hex_h), iters < PW_ITERS


# Mövcud olmayan e-poçt üçün də eyni vaxt sərf olunsun (istifadəçi sayını bildirməsin)
_DUMMY_SALT = "00" * 16
_DUMMY_HASH = hash_password("x", _DUMMY_SALT)[1]


def sha(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def bearer(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Giriş tələb olunur")
    return authorization[7:].strip()


# Sorğu limiti (şifrə təxmin hücumuna qarşı). Say bazada saxlanır ki, bütün
# server nüsxələri eyni rəqəmi görsün və yenidən başlayanda sıfırlanmasın.
MAX_FAILS = 10
FAIL_WINDOW = 300
BLOCKED_MSG = "Çox sayda uğursuz cəhd. 5 dəqiqə sonra yenidən yoxlayın"


def _count_fails(con, key: str) -> int:
    return con.execute(
        "SELECT COUNT(*) FROM auth_fails WHERE k = ? AND at > ?", (key, time.time() - FAIL_WINDOW)
    ).fetchone()[0]


def _insert_fail(con, key: str):
    t = time.time()
    con.execute("DELETE FROM auth_fails WHERE at <= ?", (t - FAIL_WINDOW,))
    con.execute("INSERT INTO auth_fails (k, at) VALUES (?, ?)", (key, t))


def check_blocked(key: str):
    with db() as con:
        if _count_fails(con, key) >= MAX_FAILS:
            raise HTTPException(429, BLOCKED_MSG)


def add_fail(key: str):
    with db() as con:
        _insert_fail(con, key)


def take_attempt(key: str):
    """Yoxlayır və cəhdi dərhal qeyd edir. Kilid eyni anda gələn sorğuların limiti keçməsinə imkan vermir."""
    with db() as con:
        con.execute("SELECT pg_advisory_xact_lock(hashtext(?))", (key,))
        if _count_fails(con, key) >= MAX_FAILS:
            raise HTTPException(429, BLOCKED_MSG)
        _insert_fail(con, key)


def clear_fails(key: str):
    with db() as con:
        con.execute("DELETE FROM auth_fails WHERE k = ?", (key,))


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "?"


def current_seller(authorization: Optional[str] = Header(None)) -> Row:
    token = bearer(authorization)
    with db() as con:
        row = con.execute(
            """SELECT s.*, se.expires_at
               FROM sessions se JOIN sellers s ON s.id = se.seller_id
               WHERE se.token_hash = ?""",
            (sha(token),),
        ).fetchone()
    if not row or datetime.fromisoformat(row["expires_at"]) < now():
        raise HTTPException(401, "Sessiya bitib, yenidən daxil olun")
    return row


def current_customer(authorization: Optional[str] = Header(None)) -> Row:
    token = bearer(authorization)
    with db() as con:
        row = con.execute(
            """SELECT c.*, cs.expires_at
               FROM customer_sessions cs JOIN customers c ON c.id = cs.customer_id
               WHERE cs.token_hash = ?""",
            (sha(token),),
        ).fetchone()
    if not row or datetime.fromisoformat(row["expires_at"]) < now():
        raise HTTPException(401, "Sessiya bitib, yenidən daxil olun")
    return row


def require_admin(request: Request, authorization: Optional[str] = Header(None)):
    if not ADMIN_TOKEN:
        raise HTTPException(503, "Admin girişi söndürülüb: ADMIN_TOKEN təyin edilməyib")
    key = "admin:" + client_ip(request)
    check_blocked(key)
    if not hmac.compare_digest(bearer(authorization).encode(), ADMIN_TOKEN.encode()):
        add_fail(key)
        raise HTTPException(403, "İcazə yoxdur")


@app.exception_handler(HTTPException)
async def http_exc(_: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


FIELD_LABELS = {
    "store_name": "Mağaza adı", "owner_name": "Ad və soyad", "category": "Kateqoriya",
    "phone": "Telefon", "email": "E-poçt", "password": "Şifrə", "city": "Şəhər",
    "about": "Haqqında", "name": "Məhsulun adı", "price": "Qiymət", "stock": "Stok",
    "image_url": "Şəkil linki", "images": "Şəkillər", "description": "Təsvir", "brand": "Marka",
    "dimensions": "Ölçülər", "material": "Material", "address": "Ünvan",
    "whatsapp": "WhatsApp", "instagram": "Instagram", "tiktok": "TikTok",
}


@app.exception_handler(RequestValidationError)
async def validation_exc(_: Request, exc: RequestValidationError):
    errs = exc.errors()
    if not errs:
        return JSONResponse({"error": "Göndərilən məlumatlar düzgün deyil"}, status_code=422)
    e = errs[0]
    field = str(e["loc"][-1]) if e.get("loc") else ""
    label = FIELD_LABELS.get(field, field or "Sahə")
    kind = e.get("type", "")
    if kind == "missing":
        msg = f"“{label}” sahəsi boş ola bilməz"
    elif "too_short" in kind or "min_length" in kind:
        msg = f"“{label}” çox qısadır"
    elif "too_long" in kind or "max_length" in kind:
        msg = f"“{label}” çox uzundur"
    else:
        msg = f"“{label}” sahəsi düzgün deyil"
    return JSONResponse({"error": msg}, status_code=422)


# ---------------------------------------------------------------
# Modellər
# ---------------------------------------------------------------
class RegisterIn(BaseModel):
    store_name: str = Field(min_length=2, max_length=40)
    owner_name: str = Field(min_length=2, max_length=80)
    category: str = Field(default="Digər", max_length=40)
    phone: str = Field(max_length=30)
    email: str = Field(max_length=120)
    password: str = Field(max_length=100)
    city: str = Field(default="", max_length=120)
    about: str = Field(default="", max_length=500)
    code: str = Field(default="", max_length=10)


class LoginIn(BaseModel):
    email: str = Field(max_length=120)
    password: str = Field(max_length=100)


class CustomerRegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=120)
    phone: str = Field(default="", max_length=30)
    password: str = Field(max_length=100)
    code: str = Field(default="", max_length=10)


class ResetIn(BaseModel):
    role: str = Field(max_length=20)
    email: str = Field(max_length=120)
    code: str = Field(default="", max_length=10)
    password: str = Field(default="", max_length=100)


class FavoritesIn(BaseModel):
    ids: List[str] = Field(default_factory=list, max_length=500)


class CustomerProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(default="", max_length=30)


class VarSizeIn(BaseModel):
    size: str = Field(max_length=20)
    stock: int = Field(default=0, ge=0, le=1_000_000)


class VariantIn(BaseModel):
    color: str = Field(max_length=40)
    stock: int = Field(default=0, ge=0, le=1_000_000)
    sizes: List[VarSizeIn] = Field(default_factory=list, max_length=30)
    images: List[str] = Field(default_factory=list, max_length=5)


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    name_bold: int = Field(default=0, ge=0, le=30)
    price: float = Field(ge=0, le=1_000_000)
    old_price: float = Field(default=0, ge=0, le=1_000_000)
    stock: int = Field(default=0, ge=0, le=1_000_000)
    image_url: str = Field(default="", max_length=500)
    images: List[str] = Field(default_factory=list, max_length=5)
    description: str = Field(default="", max_length=600)
    category: str = Field(default="", max_length=60)
    department: str = Field(default="", max_length=60)
    subcategory: str = Field(default="", max_length=60)
    brand: str = Field(default="", max_length=60)
    gender: str = Field(default="", max_length=20)
    age_group: str = Field(default="", max_length=20)
    sizes: List[str] = Field(default_factory=list, max_length=20)
    color: str = Field(default="", max_length=40)
    size_class: str = Field(default="", max_length=40)
    dimensions: str = Field(default="", max_length=60)
    material: str = Field(default="", max_length=60)
    video_url: str = Field(default="", max_length=500)
    variants: List[VariantIn] = Field(default_factory=list, max_length=10)
    size_stock: List[VarSizeIn] = Field(default_factory=list, max_length=40)


class ProfileIn(BaseModel):
    about: Optional[str] = Field(default=None, max_length=500)
    city: Optional[str] = Field(default=None, max_length=120)
    address: Optional[str] = Field(default=None, max_length=200)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    whatsapp: Optional[str] = Field(default=None, max_length=30)
    instagram: Optional[str] = Field(default=None, max_length=200)
    tiktok: Optional[str] = Field(default=None, max_length=200)
    delivery: Optional[bool] = None


class StatusIn(BaseModel):
    status: str


class HomeIn(BaseModel):
    on_home: bool


class SocialsIn(BaseModel):
    instagram: str = Field("", max_length=200)
    tiktok: str = Field("", max_length=200)
    youtube: str = Field("", max_length=200)
    facebook: str = Field("", max_length=200)
    x: str = Field("", max_length=200)


class SellerHomeIn(BaseModel):
    slots: Optional[int] = Field(default=None, ge=0, le=1000)
    all: Optional[bool] = None


EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
HTTP_RE = re.compile(r"^https?://", re.I)
HANDLE_RE = re.compile(r"^[A-Za-z0-9._]{1,60}$")
IMG_PATH_RE = re.compile(r"^/api/images/(\d+)$")

# Azərbaycan hərflərini və diakritikləri sadələşdirir: "İpək", "ipek", "IPEK" eyni sayılır
_AZ = str.maketrans({
    "İ": "i", "I": "i", "ı": "i",
    "Ə": "e", "ə": "e", "Ö": "o", "ö": "o", "Ü": "u", "ü": "u",
    "Ş": "s", "ş": "s", "Ç": "c", "ç": "c", "Ğ": "g", "ğ": "g",
})


def fold(s) -> str:
    return (s or "").strip().translate(_AZ).casefold()


def city_match(city: Optional[str], text: Optional[str]) -> bool:
    """Şəhər süzgəci: mağazanın yazdığı şəhərdə ('Bakı şəhəri', 'Bakı, Nizami küç. 12') seçilən şəhər sözü başlayırsa."""
    c = fold(city)
    if not c:
        return True
    return re.search(r"(?<![a-z0-9])" + re.escape(c), fold(text)) is not None


def multi(v) -> list:
    """Filtrdə bir neçə dəyər: 'Qara|Ağ' -> ['qara', 'ag']"""
    return [fold(x) for x in (v or "").split("|") if x.strip()]


# ---------------------------------------------------------------
# Yoxlama funksiyaları
# ---------------------------------------------------------------
def clean_url(value: str, label: str) -> str:
    v = (value or "").strip()
    if v and not HTTP_RE.match(v):
        raise HTTPException(400, f"{label} http(s) ilə başlamalıdır")
    return v


def clean_image_url(value: str, label: str) -> str:
    v = (value or "").strip()
    if v and IMG_PATH_RE.match(v):
        return v
    return clean_url(v, label)


def clean_social(value: str, domain: str, label: str) -> str:
    v = (value or "").strip()
    if not v:
        return ""
    if HTTP_RE.match(v):
        if not re.match(r"^https?://([\w-]+\.)*" + re.escape(domain) + r"(/|$)", v, re.I):
            raise HTTPException(400, f"{label} linki {domain} ünvanı olmalıdır")
        return v
    v = v.lstrip("@")
    if not HANDLE_RE.match(v):
        raise HTTPException(400, f"{label} istifadəçi adı düzgün deyil")
    return v


def normalize_az_number(value: str) -> Optional[str]:
    """050 123 45 67 / 0501234567 / 501234567 / +994501234567 -> 994501234567"""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 9:
        digits = "994" + digits
    elif len(digits) == 10 and digits.startswith("0"):
        digits = "994" + digits[1:]
    return digits if re.fullmatch(r"994\d{9}", digits) else None


def clean_phone(value: str) -> str:
    d = normalize_az_number(value)
    if not d:
        raise HTTPException(400, "Telefon nömrəsi düzgün deyil (məs: 050 123 45 67)")
    return "+" + d


def check_password(pw: str):
    """Minimum 11 simvol: 8 rəqəm + 1 böyük hərf + 1 kiçik hərf + 1 simvol (boşluq olmaz)."""
    digits = sum(c in "0123456789" for c in pw)
    ok = (
        len(pw) >= 11
        and not any(c.isspace() for c in pw)
        and digits >= 8
        and any(c.isupper() for c in pw)
        and any(c.islower() for c in pw)
        and any(not c.isalnum() for c in pw)
    )
    if not ok:
        raise HTTPException(
            400,
            "Şifrə minimum 11 simvol olmalıdır: 8 rəqəm, 1 böyük hərf, 1 kiçik hərf və 1 simvol (məs: 12345678Aa!)",
        )


def clean_whatsapp(value: str) -> str:
    """Yalnız Azərbaycan nömrəsi: 9 rəqəm (məs: 501234567) -> +994501234567"""
    v = (value or "").strip()
    if not v:
        return ""
    d = normalize_az_number(v)
    if not d:
        raise HTTPException(400, "WhatsApp nömrəsi 9 rəqəm olmalıdır (məs: 501234567)")
    return "+" + d


VIDEO_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "vimeo.com", "www.vimeo.com", "player.vimeo.com",
}
VIDEO_FILE_RE = re.compile(r"^https://[^\s]+\.(mp4|webm|mov|m4v)(\?[^\s]*)?$", re.I)


def clean_video_url(value: str, seller_id: int) -> str:
    """Qəbul olunur: satıcının öz R2 videosu, YouTube/Vimeo linki və ya birbaşa .mp4/.webm/.mov linki."""
    v = (value or "").strip()
    if not v:
        return ""
    if len(v) > 500:
        raise HTTPException(400, "Video linki çox uzundur")
    if STORAGE_ENABLED and v.startswith(f"{R2_PUBLIC_URL}/seller_{seller_id}/"):
        return v
    m = re.match(r"^https://([^/\s?#]+)(/[^\s]*)?$", v, re.I)
    if m and m.group(1).lower() in VIDEO_HOSTS:
        return v
    if VIDEO_FILE_RE.match(v):
        return v
    raise HTTPException(400, "Video linki düzgün deyil. YouTube, Vimeo və ya .mp4 linki yazın")


def clean_product(data: ProductIn, seller_id: int) -> dict:
    name = data.name.strip()
    if not name:
        raise HTTPException(400, "Məhsulun adı boş ola bilməz")

    category = data.category.strip()  # siyahıdan və ya satıcının özü yazdığı kateqoriya

    gender = data.gender.strip()
    if gender and gender not in GENDERS:
        raise HTTPException(400, "Cinsiyyət düzgün deyil")

    age_group = data.age_group.strip()
    if age_group and age_group not in AGE_GROUPS:
        raise HTTPException(400, "Yaş aralığı düzgün deyil")

    sizes = []
    for x in data.sizes:
        x = x.strip().upper()
        if x and x not in sizes:
            sizes.append(x)
    if gender in KID_GENDERS:
        sizes = []
    else:
        age_group = ""
        for x in sizes:
            if len(x) > 20:
                raise HTTPException(400, "Bədən ölçüsü çox uzundur")

    color = data.color.strip()

    size_class = data.size_class.strip()

    images = []
    for u in data.images:
        u = clean_image_url(u, "Şəkil linki")
        if len(u) > 500:
            raise HTTPException(400, "Şəkil linki çox uzundur")
        if u and u not in images:
            images.append(u)
    if not images and data.image_url.strip():
        images = [clean_image_url(data.image_url, "Şəkil linki")]
    images = images[:5]

    # Rəng variantları: hər rəngin öz ölçüləri və stoku. Ümumi stok, rəng və ölçülər buradan hesablanır.
    variants, seen = [], set()
    for v in data.variants:
        c = v.color.strip().replace(",", " ")
        if not c or fold(c) in seen:
            continue
        seen.add(fold(c))
        vs, used = [], set()
        if gender not in KID_GENDERS:
            for it in v.sizes:
                z = it.size.strip().upper().replace(",", " ")
                if z and z not in used:
                    used.add(z)
                    vs.append({"size": z, "stock": it.stock})
        vimgs = []
        for u in v.images:
            u = clean_image_url(u, "Şəkil linki")
            if u and len(u) <= 500 and u not in vimgs:
                vimgs.append(u)
        variants.append({"color": c, "stock": sum(x["stock"] for x in vs) if vs else v.stock,
                         "sizes": vs, "images": vimgs[:5]})
    stock_val = data.stock
    if variants:
        color = variants[0]["color"]
        stock_val = sum(v["stock"] for v in variants)
        sizes = []
        for v in variants:
            for x in v["sizes"]:
                if x["stock"] > 0 and x["size"] not in sizes:
                    sizes.append(x["size"])
    # Rəngsiz məhsul: hər ölçünün öz stoku (0 olan ölçü saxlanır, saytda ✕ ilə görünür)
    size_stock, ss_seen = [], set()
    if not variants and gender not in KID_GENDERS:
        for it in data.size_stock:
            z = it.size.strip().upper().replace(",", " ")
            if z and len(z) <= 20 and z not in ss_seen:
                ss_seen.add(z)
                size_stock.append({"size": z, "stock": it.stock})
        if size_stock:
            sizes = [x["size"] for x in size_stock if x["stock"] > 0]
            stock_val = sum(x["stock"] for x in size_stock)
    colors = ",".join(v["color"] for v in variants) if variants else color.replace(",", " ")
    if not images:  # ümumi şəkil yoxdursa, ilk rəngin şəkilləri əsas şəkil olur
        for v in variants:
            if v["images"]:
                images = v["images"][:5]
                break

    # Köhnə qiymət yalnız yeni qiymətdən böyükdürsə endirim sayılır
    old_price = data.old_price if data.old_price > data.price else 0

    return {
        "name": name,
        "name_bold": data.name_bold,
        "price": data.price,
        "old_price": old_price,
        "stock": stock_val,
        "variants": json.dumps(variants, ensure_ascii=False) if variants else "",
        "colors": colors,
        "size_stock": json.dumps(size_stock, ensure_ascii=False) if size_stock else "",
        "image_url": images[0] if images else "",
        "images": json.dumps(images),
        "description": data.description.strip(),
        "category": category,
        "department": data.department.strip(),
        "subcategory": data.subcategory.strip(),
        "brand": data.brand.strip(),
        "gender": gender,
        "age_group": age_group,
        "sizes": ",".join(sizes),
        "color": color,
        "size_class": size_class,
        "dimensions": data.dimensions.strip(),
        "material": data.material.strip(),
        "video_url": clean_video_url(data.video_url, seller_id),
    }


PRODUCT_FIELDS = (
    "name", "name_bold", "price", "old_price", "stock", "variants", "colors", "size_stock", "image_url", "images", "description", "category",
    "brand", "gender", "age_group", "sizes", "color", "size_class",
    "dimensions", "material", "video_url", "department", "subcategory",
)


def row_image_urls(row) -> set:
    """Məhsul sətrindəki bütün şəkil linkləri (əsas + əlavə)."""
    urls = set()
    if row["image_url"]:
        urls.add(row["image_url"])
    try:
        for u in json.loads(row["images"] or "[]"):
            if isinstance(u, str) and u:
                urls.add(u)
    except ValueError:
        pass
    try:
        if "variants" in row.keys():
            for v in json.loads(row["variants"] or "[]"):
                for u in v.get("images", []):
                    if isinstance(u, str) and u:
                        urls.add(u)
    except ValueError:
        pass
    return urls


def drop_image(con, seller_id: int, url: str):
    """Serverdə saxlanmış şəkil artıq istifadə olunmursa bazadan silir (limit dolmasın)."""
    m = IMG_PATH_RE.match(url or "")
    if not m:
        return
    iid = int(m.group(1))
    used = con.execute(
        """SELECT (SELECT COUNT(*) FROM products WHERE image_url = ? OR images LIKE ? OR variants LIKE ?)
                + (SELECT COUNT(*) FROM sellers WHERE logo_url = ?)""",
        (url, '%' + json.dumps(url) + '%', '%' + json.dumps(url) + '%', url),
    ).fetchone()[0]
    if used == 0:
        con.execute("DELETE FROM images WHERE id = ? AND seller_id = ?", (iid, seller_id))


# ---------------------------------------------------------------
# E-poçt təsdiq kodu (GMAIL_APP_PASSWORD yoxdursa, yoxlama söndürülür)
# ---------------------------------------------------------------
SITE_URL = "https://elfa-tuld.vercel.app"
CODE_MINUTES = 10
CODE_TRIES = 5


def code_html(code: str) -> str:
    """Kod məktubunun görünüşü (saytın rəngləri). Poçt proqramları üçün stillər sətir daxilindədir."""
    return f"""<!doctype html>
<html lang="az"><body style="margin:0;padding:0;background:#F7F0DF">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F7F0DF;padding:24px 12px">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:420px;background:#FFFFFF;border:1px solid #E4DCC0;border-radius:18px;overflow:hidden;font-family:Arial,Helvetica,sans-serif;text-align:center">
<tr><td style="background:#434B27;padding:24px">
<img src="{SITE_URL}/icon-192.png" width="96" height="96" alt="ELFA" style="display:block;margin:0 auto;border-radius:16px">
</td></tr>
<tr><td style="padding:28px 24px;color:#242424">
<div style="font-size:16px">Təsdiq kodunuz:</div>
<div style="margin:16px auto;display:inline-block;background:#F7F0DF;border:2px solid #E0AD3C;border-radius:12px;padding:14px 22px;font-size:32px;font-weight:bold;letter-spacing:8px;color:#434B27">{code}</div>
<div style="font-size:14px;color:#857A5E">Kod {CODE_MINUTES} dəqiqə keçərlidir.<br>Bu kodu siz istəməmisinizsə, məktubu nəzərə almayın.</div>
</td></tr>
</table>
</td></tr></table>
</body></html>"""


def send_mail(to: str, subject: str, text: str, html: str = ""):
    msg = EmailMessage()
    msg["From"] = f"ELFA <{GMAIL_USER}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15, context=ssl.create_default_context()) as smtp:
        # yalnız bir üsulla giriş: login() ikinci üsulu sınayanda Gmail-in əsl cavabı itir
        smtp.ehlo()
        smtp.user, smtp.password = GMAIL_USER, GMAIL_APP_PASSWORD
        smtp.auth("PLAIN", smtp.auth_plain)
        smtp.send_message(msg)


def check_code(key: str, code: str):
    """Kod düz deyilsə xəta qaytarır. key: email_codes cədvəlindəki açar."""
    # cəhd sayı ayrıca əməliyyatda artır ki, səhv kodda da yadda qalsın
    with db() as con:
        row = con.execute(
            """UPDATE email_codes SET attempts = attempts + 1
               WHERE email = ? AND expires_at > ? AND attempts < ? RETURNING code_hash""",
            (key, now().isoformat(), CODE_TRIES),
        ).fetchone()
    if not row:
        raise HTTPException(400, "Kodun vaxtı bitib. Xananı boş saxlayıb yenidən göndərin")
    if not hmac.compare_digest(row["code_hash"], sha(f"{key}:{code}")):
        raise HTTPException(400, "Təsdiq kodu yanlışdır")


def send_code(key: str, to: str):
    new_code = f"{secrets.randbelow(1_000_000):06d}"
    with db() as con:
        # eyni ünvana dəqiqədə birdən çox məktub getmir
        fresh = con.execute(
            """INSERT INTO email_codes (email, code_hash, expires_at, sent_at, attempts)
               VALUES (?, ?, ?, ?, 0)
               ON CONFLICT (email) DO UPDATE SET code_hash = EXCLUDED.code_hash,
                 expires_at = EXCLUDED.expires_at, sent_at = EXCLUDED.sent_at, attempts = 0
               WHERE email_codes.sent_at < ? RETURNING email""",
            (key, sha(f"{key}:{new_code}"),
             (now() + timedelta(minutes=CODE_MINUTES)).isoformat(), now().isoformat(),
             (now() - timedelta(seconds=60)).isoformat()),
        ).fetchone()
    if not fresh:
        return
    try:
        send_mail(to, f"ELFA təsdiq kodu: {new_code}",
                  f"Təsdiq kodunuz: {new_code}\n\nKod {CODE_MINUTES} dəqiqə keçərlidir.\n"
                  "Bu kodu siz istəməmisinizsə, məktubu nəzərə almayın.",
                  code_html(new_code))
    except Exception as e:
        print("mail error:", type(e).__name__, getattr(e, "smtp_code", ""),
              getattr(e, "smtp_error", b"")[:200], "password length:", len(GMAIL_APP_PASSWORD))
        with db() as con:
            con.execute("DELETE FROM email_codes WHERE email = ?", (key,))
        raise HTTPException(502, "Təsdiq kodu göndərilmədi. Bir az sonra yenidən cəhd edin")


def email_verified(request: Request, table: str, email: str, code: str) -> bool:
    """False: kod göndərildi, istifadəçidən gözlənilir. True: kod düzdür (və ya yoxlama söndürülüb)."""
    if not GMAIL_APP_PASSWORD:
        return True
    code = code.strip()
    if code:
        check_code(email, code)
        return True
    key = "mail:" + client_ip(request)
    take_attempt(key)
    with db() as con:
        if con.execute(f"SELECT 1 FROM {table} WHERE email = ?", (email,)).fetchone():
            raise HTTPException(409, "Bu e-poçt artıq qeydiyyatdan keçib")
    send_code(email, email)
    return False


# ---------------------------------------------------------------
# Unudulmuş şifrənin yenilənməsi (satıcı və alıcı; admin üçün yoxdur)
# ---------------------------------------------------------------
RESET_ROLES = {
    "seller": ("sellers", "sessions", "seller_id", "login"),
    "customer": ("customers", "customer_sessions", "customer_id", "clogin"),
}


@app.post("/api/password/reset")
def password_reset(data: ResetIn, request: Request):
    if data.role not in RESET_ROLES:
        raise HTTPException(400, "Hesab növü düzgün deyil")
    table, sessions, column, login_key = RESET_ROLES[data.role]
    email = data.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "E-poçt düzgün deyil")
    if not GMAIL_APP_PASSWORD:
        raise HTTPException(503, "Şifrəni yeniləmək hazırda mümkün deyil")
    code = data.code.strip()
    codekey = f"reset:{data.role}:{email}"

    if not code:
        key = "mail:" + client_ip(request)
        take_attempt(key)
        with db() as con:
            user = con.execute(f"SELECT 1 FROM {table} WHERE email = ?", (email,)).fetchone()
        # hesab yoxdursa da eyni cavab verilir, məktub isə getmir
        if user:
            send_code(codekey, email)
        return {"need_code": True}

    check_password(data.password)
    check_code(codekey, code)
    salt, pw = hash_password(data.password)
    with db() as con:
        user = con.execute(
            f"UPDATE {table} SET pw_salt = ?, pw_hash = ? WHERE email = ? RETURNING id",
            (salt, pw, email),
        ).fetchone()
        if not user:
            raise HTTPException(400, "Təsdiq kodu yanlışdır")
        # köhnə girişlər bağlanır
        con.execute(f"DELETE FROM {sessions} WHERE {column} = ?", (user["id"],))
        con.execute("DELETE FROM email_codes WHERE email = ?", (codekey,))
    clear_fails(f"{login_key}:{client_ip(request)}:{email}")
    return {"ok": True}


# ---------------------------------------------------------------
# Satıcı qeydiyyatı və girişi
# ---------------------------------------------------------------
@app.post("/api/sellers/register")
def register(data: RegisterIn, request: Request):
    email = data.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "E-poçt düzgün deyil")

    phone = clean_phone(data.phone)
    store_name = data.store_name.strip()
    owner_name = data.owner_name.strip()
    if len(store_name) < 2:
        raise HTTPException(400, "Mağaza adı ən azı 2 hərf olmalıdır")
    if len(owner_name) < 2:
        raise HTTPException(400, "Ad və soyad ən azı 2 hərf olmalıdır")
    category = (data.category or "").strip() or "Digər"
    if category not in SELLER_CATEGORIES:
        raise HTTPException(400, "Kateqoriya düzgün deyil")

    check_password(data.password)
    key = "sreg:" + client_ip(request)
    check_blocked(key)
    if not email_verified(request, "sellers", email, data.code):
        return {"need_code": True}
    add_fail(key)
    salt, pw = hash_password(data.password)
    try:
        with db() as con:
            con.execute(
                """INSERT INTO sellers
                   (store_name, owner_name, category, phone, email,
                    city, about, pw_salt, pw_hash, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (store_name, owner_name, category, phone, email,
                 data.city.strip(), data.about.strip(), salt, pw, now().isoformat()),
            )
            con.execute("DELETE FROM email_codes WHERE email = ?", (email,))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Bu e-poçt artıq qeydiyyatdan keçib")
    return {"ok": True, "status": "pending"}


@app.post("/api/sellers/login")
def login(data: LoginIn, request: Request):
    email = data.email.strip().lower()
    key = f"login:{client_ip(request)}:{email}"
    take_attempt(key)

    with db() as con:
        s = con.execute("SELECT * FROM sellers WHERE email = ?", (email,)).fetchone()
        ok, upgrade = verify_password(
            data.password,
            s["pw_salt"] if s else _DUMMY_SALT,
            s["pw_hash"] if s else _DUMMY_HASH,
        )
        if not s or not ok:
            raise HTTPException(401, "E-poçt və ya şifrə yanlışdır")
        if upgrade:
            nsalt, nhash = hash_password(data.password)
            con.execute("UPDATE sellers SET pw_salt = ?, pw_hash = ? WHERE id = ?", (nsalt, nhash, s["id"]))

        token = secrets.token_urlsafe(32)
        con.execute(
            "INSERT INTO sessions (token_hash, seller_id, expires_at) VALUES (?, ?, ?)",
            (sha(token), s["id"], (now() + timedelta(days=SESSION_DAYS)).isoformat()),
        )
        con.execute("DELETE FROM sessions WHERE expires_at < ?", (now().isoformat(),))

    clear_fails(key)
    return {"token": token, "store_name": s["store_name"], "status": s["status"]}


# ---------------------------------------------------------------
# Müştəri (alıcı) hesabı
# ---------------------------------------------------------------
@app.post("/api/customers/register")
def customer_register(data: CustomerRegisterIn, request: Request):
    email = data.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "E-poçt düzgün deyil")
    full_name = data.full_name.strip()
    if len(full_name) < 2:
        raise HTTPException(400, "Ad və soyad ən azı 2 hərf olmalıdır")
    phone = clean_phone(data.phone) if data.phone.strip() else ""
    check_password(data.password)

    # Eyni IP-dən kütləvi qeydiyyatın qarşısını alır
    key = "creg:" + client_ip(request)
    check_blocked(key)
    if not email_verified(request, "customers", email, data.code):
        return {"need_code": True}
    add_fail(key)

    salt, pw = hash_password(data.password)
    try:
        with db() as con:
            row = con.execute(
                """INSERT INTO customers (full_name, email, phone, pw_salt, pw_hash, created_at)
                   VALUES (?, ?, ?, ?, ?, ?) RETURNING id""",
                (full_name, email, phone, salt, pw, now().isoformat()),
            ).fetchone()
            token = secrets.token_urlsafe(32)
            con.execute(
                "INSERT INTO customer_sessions (token_hash, customer_id, expires_at) VALUES (?, ?, ?)",
                (sha(token), row["id"], (now() + timedelta(days=SESSION_DAYS)).isoformat()),
            )
            con.execute("DELETE FROM email_codes WHERE email = ?", (email,))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Bu e-poçt artıq qeydiyyatdan keçib")
    return {"token": token, "full_name": full_name}


@app.post("/api/customers/login")
def customer_login(data: LoginIn, request: Request):
    email = data.email.strip().lower()
    key = f"clogin:{client_ip(request)}:{email}"
    take_attempt(key)

    with db() as con:
        c = con.execute("SELECT * FROM customers WHERE email = ?", (email,)).fetchone()
        ok, upgrade = verify_password(
            data.password,
            c["pw_salt"] if c else _DUMMY_SALT,
            c["pw_hash"] if c else _DUMMY_HASH,
        )
        if not c or not ok:
            raise HTTPException(401, "E-poçt və ya şifrə yanlışdır")
        if upgrade:
            nsalt, nhash = hash_password(data.password)
            con.execute("UPDATE customers SET pw_salt = ?, pw_hash = ? WHERE id = ?", (nsalt, nhash, c["id"]))

        token = secrets.token_urlsafe(32)
        con.execute(
            "INSERT INTO customer_sessions (token_hash, customer_id, expires_at) VALUES (?, ?, ?)",
            (sha(token), c["id"], (now() + timedelta(days=SESSION_DAYS)).isoformat()),
        )
        con.execute("DELETE FROM customer_sessions WHERE expires_at < ?", (now().isoformat(),))

    clear_fails(key)
    return {"token": token, "full_name": c["full_name"]}


@app.post("/api/customer/logout")
def customer_logout(
    authorization: Optional[str] = Header(None),
    c: Row = Depends(current_customer),
):
    with db() as con:
        con.execute("DELETE FROM customer_sessions WHERE token_hash = ?", (sha(bearer(authorization)),))
    return {"ok": True}


@app.get("/api/customer/me")
def customer_me(c: Row = Depends(current_customer)):
    return {"id": c["id"], "full_name": c["full_name"], "email": c["email"], "phone": c["phone"]}


@app.put("/api/customer/profile")
def customer_profile(data: CustomerProfileIn, c: Row = Depends(current_customer)):
    full_name = data.full_name.strip()
    if len(full_name) < 2:
        raise HTTPException(400, "Ad və soyad ən azı 2 hərf olmalıdır")
    phone = clean_phone(data.phone) if data.phone.strip() else ""
    with db() as con:
        con.execute(
            "UPDATE customers SET full_name = ?, phone = ? WHERE id = ?",
            (full_name, phone, c["id"]),
        )
    return {"ok": True, "full_name": full_name, "phone": phone}


def favorite_ids(con, customer_id: int) -> List[str]:
    rows = con.execute(
        """SELECT f.product_id
           FROM customer_favorites f
           JOIN products p ON p.id = f.product_id
           JOIN sellers s ON s.id = p.seller_id
           WHERE f.customer_id = ? AND s.status = 'approved'
           ORDER BY f.created_at, f.product_id""",
        (customer_id,),
    ).fetchall()
    return [str(r["product_id"]) for r in rows]


class RatingIn(BaseModel):
    stars: int = Field(ge=1, le=5)


@app.get("/api/customer/ratings/{pid}")
def customer_rating(pid: int, c: Row = Depends(current_customer)):
    with db() as con:
        row = con.execute(
            "SELECT stars FROM product_ratings WHERE customer_id = ? AND product_id = ?", (c["id"], pid)
        ).fetchone()
    return {"stars": row["stars"] if row else 0}


@app.put("/api/customer/ratings/{pid}")
def customer_rate(pid: int, data: RatingIn, c: Row = Depends(current_customer)):
    with db() as con:
        if not approved_rows(con, product_id=pid):
            raise HTTPException(404, "Məhsul tapılmadı")
        con.execute(
            """INSERT INTO product_ratings (customer_id, product_id, stars, created_at) VALUES (?, ?, ?, ?)
               ON CONFLICT (customer_id, product_id) DO UPDATE SET stars = EXCLUDED.stars""",
            (c["id"], pid, data.stars, now().isoformat()),
        )
        row = approved_rows(con, product_id=pid)[0]
    return {"stars": data.stars, "rating": float(row["rating"] or 0), "rating_count": row["rating_count"]}


@app.get("/api/customer/favorites")
def customer_favorites(c: Row = Depends(current_customer)):
    with db() as con:
        return {"ids": favorite_ids(con, c["id"])}


@app.post("/api/customer/favorites")
def customer_favorites_add(data: FavoritesIn, c: Row = Depends(current_customer)):
    """Verilən məhsulları sevimlilərə əlavə edir (olanlar təkrarlanmır) və tam siyahını qaytarır."""
    with db() as con:
        for raw in data.ids:
            pid = raw.strip()
            if not pid.isdigit() or len(pid) > 18:
                continue
            con.execute(
                """INSERT INTO customer_favorites (customer_id, product_id, created_at)
                   SELECT ?, id, ? FROM products WHERE id = ?
                   ON CONFLICT DO NOTHING""",
                (c["id"], now().isoformat(), int(pid)),
            )
        return {"ids": favorite_ids(con, c["id"])}


@app.delete("/api/customer/favorites/{pid}")
def customer_favorites_remove(pid: int, c: Row = Depends(current_customer)):
    with db() as con:
        con.execute(
            "DELETE FROM customer_favorites WHERE customer_id = ? AND product_id = ?",
            (c["id"], pid),
        )
        return {"ids": favorite_ids(con, c["id"])}


@app.post("/api/seller/logout")
def logout(
    authorization: Optional[str] = Header(None),
    s: Row = Depends(current_seller),
):
    with db() as con:
        con.execute("DELETE FROM sessions WHERE token_hash = ?", (sha(bearer(authorization)),))
    return {"ok": True}


def home_used(con, seller_id: int) -> int:
    return con.execute(
        "SELECT COUNT(*) FROM products WHERE seller_id = ? AND on_home = 1",
        (seller_id,),
    ).fetchone()[0]


def seller_private(s: Row, used: int = 0) -> dict:
    return {
        "home_slots": s["home_slots"],
        "home_used": used,
        "store_name": s["store_name"],
        "owner_name": s["owner_name"],
        "email": s["email"],
        "status": s["status"],
        "category": s["category"],
        "phone": s["phone"],
        "city": s["city"],
        "address": s["address"],
        "about": s["about"],
        "logo_url": s["logo_url"],
        "whatsapp": s["whatsapp"],
        "instagram": s["instagram"],
        "tiktok": s["tiktok"],
        "delivery": bool(s["delivery"]),
    }


@app.get("/api/seller/me")
def me(s: Row = Depends(current_seller)):
    with db() as con:
        used = home_used(con, s["id"])
    return seller_private(s, used)


@app.put("/api/seller/profile")
def update_profile(data: ProfileIn, s: Row = Depends(current_seller)):
    raw = data.model_dump(exclude_unset=True)
    upd = {}
    for key, value in raw.items():
        if value is None:
            continue
        if key == "delivery":
            upd[key] = int(value)
            continue
        value = value.strip()
        if key == "logo_url":
            value = clean_image_url(value, "Loqo linki")
        elif key == "whatsapp":
            value = clean_whatsapp(value)
        elif key == "instagram":
            value = clean_social(value, "instagram.com", "Instagram")
        elif key == "tiktok":
            value = clean_social(value, "tiktok.com", "TikTok")
        upd[key] = value

    with db() as con:
        old_logo = s["logo_url"]
        if upd:
            sets = ", ".join(f"{k} = ?" for k in upd)  # açarlar yalnız ProfileIn-dən gəlir
            con.execute(f"UPDATE sellers SET {sets} WHERE id = ?", (*upd.values(), s["id"]))
            if "logo_url" in upd and upd["logo_url"] != old_logo:
                drop_image(con, s["id"], old_logo)
        row = con.execute("SELECT * FROM sellers WHERE id = ?", (s["id"],)).fetchone()
        used = home_used(con, s["id"])
    return seller_private(row, used)


# ---------------------------------------------------------------
# Şəkil yükləmə
# ---------------------------------------------------------------
MAX_IMAGE_BYTES = 3 * 1024 * 1024
MAX_IMAGES_PER_SELLER = 300
# Təsdiqlənməmiş mağaza bazanı doldura bilməsin (hər kəs qeydiyyatdan keçə bilir)
PENDING_MAX_IMAGES = 30
PENDING_MAX_PRODUCTS = 20


def sniff_image(b: bytes) -> Optional[str]:
    if b.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    return None


@app.post("/api/seller/upload")
async def upload_image(request: Request, s: Row = Depends(current_seller)):
    if s["status"] == "rejected":
        raise HTTPException(403, "Mağazanız rədd edilib")

    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Şəkil çox böyükdür (maksimum 3 MB)")

    body = await request.body()
    if not body:
        raise HTTPException(400, "Şəkil boşdur")
    if len(body) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Şəkil çox böyükdür (maksimum 3 MB)")

    mime = sniff_image(body)
    if not mime:
        raise HTTPException(400, "Yalnız JPG, PNG və ya WEBP şəkil yüklənə bilər")

    with db() as con:
        n = con.execute("SELECT COUNT(*) FROM images WHERE seller_id = ?", (s["id"],)).fetchone()[0]
        if s["status"] != "approved" and n >= PENDING_MAX_IMAGES:
            raise HTTPException(403, f"Mağaza təsdiqlənənə qədər maksimum {PENDING_MAX_IMAGES} şəkil yükləmək olar")
        if n >= MAX_IMAGES_PER_SELLER:
            raise HTTPException(400, "Şəkil limiti doldu. Lazımsız məhsulları silin")
        cur = con.execute(
            "INSERT INTO images (seller_id, mime, data, created_at) VALUES (?, ?, ?, ?) RETURNING id",
            (s["id"], mime, body, now().isoformat()),
        )
    return {"url": f"/api/images/{cur.fetchone()['id']}"}


def sigv4_presign(
    method: str, host: str, path: str, access_key: str, secret: str,
    region: str, service: str, when: datetime, expires: int, content_type: str,
) -> str:
    """AWS SigV4 ilə imzalanmış link. 'content-type' və 'host' başlıqları imzalanır."""
    amz_date = when.strftime("%Y%m%dT%H%M%SZ")
    day = when.strftime("%Y%m%d")
    scope = f"{day}/{region}/{service}/aws4_request"
    enc = lambda x: quote(x, safe="-_.~")

    params = {
        "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
        "X-Amz-Credential": f"{access_key}/{scope}",
        "X-Amz-Date": amz_date,
        "X-Amz-Expires": str(expires),
        "X-Amz-SignedHeaders": "content-type;host",
    }
    canonical_qs = "&".join(f"{enc(k)}={enc(v)}" for k, v in sorted(params.items()))
    canonical_request = "\n".join([
        method, path, canonical_qs,
        f"content-type:{content_type}\nhost:{host}\n",
        "content-type;host", "UNSIGNED-PAYLOAD",
    ])
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256", amz_date, scope,
        hashlib.sha256(canonical_request.encode()).hexdigest(),
    ])

    def h(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode(), hashlib.sha256).digest()

    k = h(("AWS4" + secret).encode(), day)
    k = h(k, region)
    k = h(k, service)
    k = h(k, "aws4_request")
    signature = hmac.new(k, string_to_sign.encode(), hashlib.sha256).hexdigest()
    return f"https://{host}{path}?{canonical_qs}&X-Amz-Signature={signature}"


UPLOAD_TYPES = {
    "image": {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"},
    "video": {
        "video/mp4": "mp4", "video/quicktime": "mov",
        "video/webm": "webm", "video/x-m4v": "m4v",
    },
}


class UploadUrlIn(BaseModel):
    kind: str
    content_type: str


@app.post("/api/seller/upload-url")
def upload_url(data: UploadUrlIn, s: Row = Depends(current_seller)):
    if not STORAGE_ENABLED:
        raise HTTPException(503, "Fayl yükləmə hələ aktiv edilməyib")
    if s["status"] != "approved":
        raise HTTPException(403, "Mağazanız təsdiqlənəndən sonra yükləmək olar")

    ctype = data.content_type.strip().lower()
    exts = UPLOAD_TYPES.get(data.kind)
    ext = exts.get(ctype) if exts else None
    if not ext:
        raise HTTPException(400, "Bu fayl növü dəstəklənmir")

    key = f"seller_{s['id']}/{int(time.time())}_{secrets.token_hex(6)}.{ext}"
    host = f"{R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
    path = f"/{R2_BUCKET}/{quote(key, safe='/-_.~')}"
    url = sigv4_presign(
        "PUT", host, path, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY,
        "auto", "s3", now(), 3600, ctype,
    )
    return {"upload_url": url, "public_url": f"{R2_PUBLIC_URL}/{key}"}


@app.get("/api/images/{iid}")
def get_image(iid: int, request: Request):
    with db() as con:
        row = con.execute("SELECT mime, data FROM images WHERE id = ?", (iid,)).fetchone()
    if not row:
        raise HTTPException(404, "Şəkil tapılmadı")
    data = bytes(row["data"])
    # Əvvəl "immutable" keş var idi: baza sıfırlananda eyni nömrə (id) başqa şəkilə düşür,
    # brauzer isə köhnə şəkli göstərirdi. İndi ETag ilə hər dəfə yoxlanılır (dəyişməyibsə 304).
    etag = '"' + hashlib.sha256(data).hexdigest()[:32] + '"'
    headers = {"ETag": etag, "Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    return Response(content=data, media_type=row["mime"], headers=headers)


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


# ---------------------------------------------------------------
# Məhsullar
# ---------------------------------------------------------------
def product_dict(r: Row) -> dict:
    keys = r.keys()
    data = {
        k: r[k]
        for k in (
            "id", "name", "price", "old_price", "stock", "image_url", "description",
            "category", "brand", "gender", "age_group", "color",
            "size_class", "dimensions", "material", "video_url",
            "department", "subcategory",
        )
    }
    data["name_bold"] = r["name_bold"] if "name_bold" in r.keys() else 0
    data["sizes"] = [x for x in (r["sizes"] or "").split(",") if x]
    try:
        data["variants"] = json.loads(r["variants"] or "[]") if "variants" in keys else []
    except ValueError:
        data["variants"] = []
    try:
        data["size_stock"] = json.loads(r["size_stock"] or "[]") if "size_stock" in keys else []
    except ValueError:
        data["size_stock"] = []
    cols = [x for x in ((r["colors"] if "colors" in keys else "") or "").split(",") if x]
    data["colors"] = cols or ([r["color"]] if r["color"] else [])
    imgs = []
    if "images" in keys:
        try:
            imgs = [u for u in json.loads(r["images"] or "[]") if isinstance(u, str) and u]
        except ValueError:
            imgs = []
    if not imgs and r["image_url"]:
        imgs = [r["image_url"]]
    data["images"] = imgs
    data["on_home"] = bool(r["on_home"])
    if "store_name" in keys:
        data["store_name"] = r["store_name"]
    return data


def wa_url(number: str) -> str:
    digits = re.sub(r"\D", "", number or "")
    return f"https://wa.me/{digits}" if digits else ""


def instagram_url(v: str) -> str:
    if not v:
        return ""
    return v if HTTP_RE.match(v) else "https://instagram.com/" + v


def tiktok_url(v: str) -> str:
    if not v:
        return ""
    return v if HTTP_RE.match(v) else "https://www.tiktok.com/@" + v


def public_product_dict(r: Row) -> dict:
    data = product_dict(r)
    data["store_id"] = r["seller_id"]
    data["store_city"] = r["store_city"]
    data["store_category"] = r["store_category"]
    data["store_logo_url"] = r["store_logo"]
    data["store_phone"] = r["store_phone"]
    data["store_delivery"] = bool(r["store_delivery"])
    data["rating"] = float(r["rating"] or 0)
    data["rating_count"] = r["rating_count"]
    # Mağazanın WhatsApp nömrəsi yoxdursa, telefon nömrəsi ilə WhatsApp linki düzəlir
    data["store_whatsapp_url"] = wa_url(r["store_whatsapp"] or r["store_phone"])
    return data


def public_store_dict(s: Row, product_count: Optional[int] = None) -> dict:
    data = {
        "id": s["id"],
        "store_name": s["store_name"],
        "category": s["category"],
        "city": s["city"],
        "address": s["address"],
        "about": s["about"],
        "logo_url": s["logo_url"],
        "phone": s["phone"],
        "whatsapp": s["whatsapp"],
        "whatsapp_url": wa_url(s["whatsapp"] or s["phone"]),
        "instagram_url": instagram_url(s["instagram"]),
        "tiktok_url": tiktok_url(s["tiktok"]),
        "delivery": bool(s["delivery"]),
    }
    if product_count is not None:
        data["product_count"] = product_count
    return data


@app.get("/api/seller/products")
def my_products(s: Row = Depends(current_seller)):
    with db() as con:
        rows = con.execute(
            "SELECT * FROM products WHERE seller_id = ? ORDER BY id DESC", (s["id"],)
        ).fetchall()
    return [product_dict(r) for r in rows]


@app.post("/api/seller/products")
def add_product(data: ProductIn, s: Row = Depends(current_seller)):
    if s["status"] == "rejected":
        raise HTTPException(403, "Mağazanız rədd edilib, məhsul əlavə etmək olmaz")
    f = clean_product(data, s["id"])
    # Təsdiq gözləyən mağaza da məhsul əlavə edə bilər; məhsul yalnız təsdiqdən sonra ictimai görünür.
    with db() as con:
        if s["status"] != "approved":
            n = con.execute("SELECT COUNT(*) FROM products WHERE seller_id = ?", (s["id"],)).fetchone()[0]
            if n >= PENDING_MAX_PRODUCTS:
                raise HTTPException(403, f"Mağaza təsdiqlənənə qədər maksimum {PENDING_MAX_PRODUCTS} məhsul əlavə etmək olar")
        cur = con.execute(
            f"""INSERT INTO products
                (seller_id, {", ".join(PRODUCT_FIELDS)}, created_at)
                VALUES (?, {", ".join("?" for _ in PRODUCT_FIELDS)}, ?) RETURNING id""",
            (s["id"], *[f[k] for k in PRODUCT_FIELDS], now().isoformat()),
        )
        row = con.execute("SELECT * FROM products WHERE id = ?", (cur.fetchone()["id"],)).fetchone()
    return product_dict(row)


@app.put("/api/seller/products/{pid}/home")
def seller_set_home(pid: int, data: HomeIn, s: Row = Depends(current_seller)):
    with db() as con:
        p = con.execute(
            "SELECT id, on_home FROM products WHERE id = ? AND seller_id = ?",
            (pid, s["id"]),
        ).fetchone()
        if not p:
            raise HTTPException(404, "Məhsul tapılmadı")

        if data.on_home and not p["on_home"]:
            used = home_used(con, s["id"])
            if used >= s["home_slots"]:
                raise HTTPException(400, f"Ana səhifə limitiniz dolub ({used}/{s['home_slots']})")

        con.execute("UPDATE products SET on_home = ? WHERE id = ?", (1 if data.on_home else 0, pid))
        used = home_used(con, s["id"])
    return {"ok": True, "on_home": data.on_home, "home_used": used, "home_slots": s["home_slots"]}


@app.put("/api/seller/products/{pid}")
def update_product(pid: int, data: ProductIn, s: Row = Depends(current_seller)):
    """Məhsulu tam yeniləyir. Göndərilməyən sahə boşaldılır, ona görə bütün sahələri göndərin.
    'on_home' bu sorğu ilə dəyişmir."""
    if s["status"] == "rejected":
        raise HTTPException(403, "Mağazanız rədd edilib")
    f = clean_product(data, s["id"])
    with db() as con:
        old = con.execute(
            "SELECT image_url, images, variants FROM products WHERE id = ? AND seller_id = ?", (pid, s["id"])
        ).fetchone()
        if not old:
            raise HTTPException(404, "Məhsul tapılmadı")
        con.execute(
            f"""UPDATE products SET {", ".join(k + " = ?" for k in PRODUCT_FIELDS)}
                WHERE id = ? AND seller_id = ?""",
            (*[f[k] for k in PRODUCT_FIELDS], pid, s["id"]),
        )
        new_urls = {f["image_url"], *json.loads(f["images"]),
                    *[u for v in json.loads(f["variants"] or "[]") for u in v.get("images", [])]}
        for u in row_image_urls(old) - new_urls:
            drop_image(con, s["id"], u)
        row = con.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    return product_dict(row)


@app.delete("/api/seller/products/{pid}")
def delete_product(pid: int, s: Row = Depends(current_seller)):
    with db() as con:
        old = con.execute(
            "SELECT image_url, images, variants FROM products WHERE id = ? AND seller_id = ?", (pid, s["id"])
        ).fetchone()
        if not old:
            raise HTTPException(404, "Məhsul tapılmadı")
        con.execute("DELETE FROM products WHERE id = ? AND seller_id = ?", (pid, s["id"]))
        for u in row_image_urls(old):
            drop_image(con, s["id"], u)
    return {"ok": True}


# ---------------------------------------------------------------
# İctimai məhsullar (yalnız təsdiqlənmiş mağazalar)
# ---------------------------------------------------------------
def approved_rows(con, store_id: Optional[int] = None, product_id: Optional[int] = None):
    sql = """SELECT p.*, s.store_name,
                    s.home_all AS store_home_all,
                    s.category AS store_category,
                    s.city AS store_city,
                    s.phone AS store_phone,
                    s.whatsapp AS store_whatsapp,
                    s.logo_url AS store_logo,
                    s.delivery AS store_delivery,
                    (SELECT ROUND(AVG(r.stars), 1) FROM product_ratings r WHERE r.product_id = p.id) AS rating,
                    (SELECT COUNT(*) FROM product_ratings r WHERE r.product_id = p.id) AS rating_count
             FROM products p
             JOIN sellers s ON s.id = p.seller_id
             WHERE s.status = 'approved'"""
    args = []
    if store_id is not None:
        sql += " AND s.id = ?"
        args.append(store_id)
    if product_id is not None:
        sql += " AND p.id = ?"
        args.append(product_id)
    sql += " ORDER BY p.id DESC"
    return con.execute(sql, args).fetchall()


# ELFA-nın öz sosial hesabları: (sayt ünvanının başlanğıcı, icazəli domenlər)
SOCIAL_SITES = {
    "instagram": ("https://www.instagram.com/", ("instagram.com",)),
    "tiktok": ("https://www.tiktok.com/@", ("tiktok.com",)),
    "youtube": ("https://www.youtube.com/@", ("youtube.com", "youtu.be")),
    "facebook": ("https://www.facebook.com/", ("facebook.com", "fb.com")),
    "x": ("https://x.com/", ("x.com", "twitter.com")),
}
SOCIAL_DEFAULTS = {"instagram": "https://www.instagram.com/elfashop2026"}


def social_url(net: str, value: str) -> str:
    """İstifadəçi adı və ya tam link qəbul edir, həmişə https link qaytarır."""
    value = value.strip()
    if not value:
        return ""
    base, domains = SOCIAL_SITES[net]
    name = value.lstrip("@")
    looks_like_link = "/" in value or any(value.lower().removeprefix("www.").startswith(d) for d in domains)
    if not looks_like_link and re.fullmatch(r"[A-Za-z0-9._-]{1,60}", name):
        return base + name
    url = re.sub(r"^https?://", "", value, flags=re.I)
    host, _, path = url.partition("/")
    host = host.lower()
    for prefix in ("www.", "m."):
        host = host.removeprefix(prefix)
    if host not in domains or not path or not re.fullmatch(r"[A-Za-z0-9._~@/?=&%+-]+", path):
        raise HTTPException(400, f"{net}: istifadəçi adı və ya düzgün link yazın")
    return "https://" + url


def read_socials() -> dict:
    with db() as con:
        rows = con.execute("SELECT key, value FROM site_settings WHERE key LIKE ?", ("social:%",)).fetchall()
    saved = {r["key"][7:]: r["value"] for r in rows}
    return {n: saved.get(n, SOCIAL_DEFAULTS.get(n, "")) for n in SOCIAL_SITES}


@app.get("/api/socials")
def socials():
    return read_socials()


@app.post("/api/admin/socials", dependencies=[Depends(require_admin)])
def admin_set_socials(data: SocialsIn):
    urls = {n: social_url(n, getattr(data, n)) for n in SOCIAL_SITES}
    with db() as con:
        for n, url in urls.items():
            con.execute(
                """INSERT INTO site_settings (key, value) VALUES (?, ?)
                   ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value""",
                ("social:" + n, url),
            )
    return urls


@app.get("/api/options")
def options():
    return {
        "categories": CATEGORIES,
        "genders": GENDERS,
        "age_groups": AGE_GROUPS,
        "clothing_sizes": CLOTHING_SIZES,
        "shoe_sizes": SHOE_SIZES,
        "colors": COLORS,
        "size_classes": SIZE_CLASSES,
        "storage_enabled": STORAGE_ENABLED,
    }


@app.get("/api/filters")
def filters(category: Optional[str] = None):
    with db() as con:
        all_rows = approved_rows(con)
    rows = all_rows
    if category:
        rows = [r for r in rows if fold(r["category"]) in multi(category)]

    def distinct(col, src=None):
        seen = {}
        for r in (rows if src is None else src):
            v = (r[col] or "").strip()
            if v and fold(v) not in seen:
                seen[fold(v)] = v
        return sorted(seen.values(), key=fold)

    menu = {}
    for r in all_rows:
        d = (r["department"] or "").strip()
        c = (r["category"] or "").strip()
        s = (r["subcategory"] or "").strip()
        if d and c:
            menu.setdefault((fold(d), fold(c), fold(s)),
                            {"department": d, "category": c, "subcategory": s})

    prices = [r["price"] for r in rows]
    return {
        "brands": distinct("brand"),
        "materials": distinct("material"),
        # bütün (süzülməmiş) kateqoriyalar: satıcıların özü yazdıqları da daxildir
        "categories": distinct("category", all_rows),
        # satıcıların yazdığı üst kateqoriya / kateqoriya / alt kateqoriya (menyuya qoşulur)
        "menu": list(menu.values()),
        "price": {
            "min": min(prices) if prices else None,
            "max": max(prices) if prices else None,
        },
    }


@app.get("/api/products")
def public_products(
    response: Response,
    q: Optional[str] = None,
    category: Optional[str] = None,
    brand: Optional[str] = None,
    gender: Optional[str] = None,
    age: Optional[str] = None,
    size: Optional[str] = None,
    color: Optional[str] = None,
    material: Optional[str] = None,
    size_class: Optional[str] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    store_id: Optional[int] = None,
    store_category: Optional[str] = None,
    department: Optional[str] = None,
    subcategory: Optional[str] = None,
    home: Optional[bool] = None,
    sale: Optional[bool] = None,
    city: Optional[str] = None,
    sort: Optional[str] = None,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    with db() as con:
        rows = approved_rows(con, store_id)

    words = fold(q).split() if q else []
    result = []
    for r in rows:
        if home and not (r["on_home"] or r["store_home_all"]):
            continue
        if sale and not (r["old_price"] and r["old_price"] > r["price"]):
            continue
        if city and not city_match(city, r["store_city"]):
            continue
        if category and fold(r["category"]) not in multi(category):
            continue
        if store_category and fold(r["store_category"]) != fold(store_category):
            continue
        if department:
            pd = (r["department"] or "").strip()
            if pd:
                if fold(pd) != fold(department):
                    continue
            elif fold(r["store_category"]) != fold(department):
                continue  # köhnə məhsul (üst kateqoriyası yoxdur): mağazanın kateqoriyasına görə
        if subcategory and fold(r["subcategory"]) != fold(subcategory):
            continue
        if brand and fold(r["brand"]) not in multi(brand):
            continue
        if gender and fold(r["gender"]) not in multi(gender):
            continue
        if age and (r["age_group"] or "") not in [x.strip() for x in age.split("|")]:
            continue
        if size and not ({x.strip().upper() for x in size.split("|") if x.strip()} & set((r["sizes"] or "").split(","))):
            continue
        if color:
            cs = [fold(x) for x in (r["colors"] or "").split(",") if x] or [fold(r["color"])]
            if not (set(multi(color)) & set(cs)):
                continue
        if material and fold(r["material"]) not in multi(material):
            continue
        if size_class and fold(r["size_class"]) not in multi(size_class):
            continue
        if price_min is not None and r["price"] < price_min:
            continue
        if price_max is not None and r["price"] > price_max:
            continue
        if words:
            text = fold(" ".join([
                r["name"], r["brand"], r["store_name"], r["category"],
                r["description"], r["material"], r["color"], r["colors"], r["gender"],
                r["department"], r["subcategory"],
            ]))
            if not all(w in text for w in words):
                continue
        result.append(r)

    # Həmişə stokda olanlar əvvəl, qalanlar sonda. Qalan sıra "sort" parametrinə görə.
    # (approved_rows artıq ən yenidən köhnəyə düzür; Python sort sabitdir, bərabərlikdə bu sıra qalır)
    if sort == "price_asc":
        result.sort(key=lambda r: (r["stock"] <= 0, r["price"]))
    elif sort == "price_desc":
        result.sort(key=lambda r: (r["stock"] <= 0, -r["price"]))
    elif sort == "newest":
        # Ən yenilər: mağazaların əlavə etdiyi vaxta görə təzədən köhnəyə
        result.sort(key=lambda r: (r["created_at"] or "", r["id"]), reverse=True)
    elif sort == "rating":
        # Ən yüksək reytinq: orta ulduz, bərabərdirsə səsi çox olan əvvəl
        result.sort(key=lambda r: (r["stock"] <= 0, -float(r["rating"] or 0), -r["rating_count"]))
    elif sort == "discount":
        def _disc(r):
            return (r["old_price"] - r["price"]) / r["old_price"] if r["old_price"] and r["old_price"] > r["price"] else 0
        result.sort(key=lambda r: (r["stock"] <= 0, -_disc(r)))
    else:
        # Tövsiyə olunan: ana səhifə üçün seçilmiş məhsullar əvvəl
        result.sort(key=lambda r: (r["stock"] <= 0, 0 if (r["on_home"] or r["store_home_all"]) else 1))
    response.headers["X-Total-Count"] = str(len(result))
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"
    return [public_product_dict(r) for r in result[offset:offset + limit]]


def cover_key(r) -> str:
    """Şəkil üst kateqoriya + kateqoriya + alt kateqoriya üzrə ayrılır (Qadın Sviter ilə Kişi Sviter qarışmasın)."""
    k = r.keys()
    dep = (r["department"] if "department" in k else "") or (r["store_category"] if "store_category" in k else "")
    return "|".join(fold(x) for x in (dep, r["category"] or "", r["subcategory"] or ""))


@app.get("/api/category-images")
def category_images():
    """Alt kateqoriya şəkli: ilk yüklənən məhsulun şəkli. O məhsul silinibsə (və ya təsdiqdən çıxıbsa),
    ən son yüklənən məhsulun şəkli seçilir və sonra o yadda saxlanır."""
    out = {}
    with db() as con:
        rows = approved_rows(con)  # ən yenisi əvvəldə
        by_id = {r["id"]: r for r in rows}
        cover = {r["sub_key"]: r["product_id"] for r in con.execute("SELECT sub_key, product_id FROM category_cover")}
        groups = {}
        for r in rows:
            sub = (r["subcategory"] or "").strip()
            if sub and (r["image_url"] or "").strip():
                groups.setdefault(cover_key(r), []).append(r)
        for key, items in groups.items():
            chosen = by_id.get(cover.get(key))
            if chosen is None or cover_key(chosen) != key or not (chosen["image_url"] or "").strip():
                # yadda saxlanmış yoxdur və ya silinib: ilk dəfədirsə ən köhnəsi, silinibsə ən sonuncu
                chosen = items[0] if key in cover else items[-1]
                con.execute("INSERT INTO category_cover (sub_key, product_id) VALUES (?, ?) "
                            "ON CONFLICT (sub_key) DO UPDATE SET product_id = EXCLUDED.product_id", (key, chosen["id"]))
            out["|".join(key.split("|"))] = chosen["image_url"].strip()
    return out


@app.get("/api/suggest")
def suggest(q: str = Query("", max_length=60)):
    """Axtarış qutusu üçün sürətli təkliflər: məhsul, mağaza, kateqoriya."""
    w = fold(q)
    if len(w) < 2:
        return {"products": [], "stores": [], "categories": []}
    words = w.split()
    with db() as con:
        rows = approved_rows(con)
        stores = con.execute("SELECT id, store_name, logo_url, category FROM sellers WHERE status = 'approved'").fetchall()
    prods, cats = [], {}
    for r in rows:
        text = fold(" ".join([r["name"], r["brand"], r["category"], r["subcategory"]]))
        if all(x in text for x in words):
            if len(prods) < 6:
                prods.append({"id": r["id"], "name": r["name"], "price": r["price"],
                              "image_url": r["image_url"], "category": r["subcategory"] or r["category"]})
        for c in (r["category"], r["subcategory"]):
            c = (c or "").strip()
            if c and w in fold(c) and fold(c) not in cats:
                cats[fold(c)] = c
    st = [{"id": s["id"], "store_name": s["store_name"], "logo_url": s["logo_url"], "category": s["category"]}
          for s in stores if w in fold(s["store_name"])][:3]
    return {"products": prods, "stores": st, "categories": list(cats.values())[:4]}


@app.get("/api/products/{pid}")
def public_product(pid: int):
    with db() as con:
        rows = approved_rows(con, product_id=pid)
    if not rows:
        raise HTTPException(404, "Məhsul tapılmadı")
    return public_product_dict(rows[0])


# ---------------------------------------------------------------
# İctimai mağazalar
# ---------------------------------------------------------------
@app.get("/api/stores")
def public_stores(city: Optional[str] = None):
    with db() as con:
        stores = con.execute("SELECT * FROM sellers WHERE status = 'approved'").fetchall()
        stores = [s for s in stores if city_match(city, s["city"])]
        counts = {
            r["seller_id"]: r["n"]
            for r in con.execute("SELECT seller_id, COUNT(*) AS n FROM products GROUP BY seller_id")
        }
        covers = {
            r["seller_id"]: r["image_url"]
            for r in con.execute(
                """SELECT seller_id, image_url FROM products
                   WHERE id IN (SELECT MAX(id) FROM products
                                WHERE image_url != '' GROUP BY seller_id)"""
            )
        }

    stores = sorted(stores, key=lambda s: fold(s["store_name"]))
    out = []
    for s in stores:
        d = public_store_dict(s, counts.get(s["id"], 0))
        d["cover_url"] = covers.get(s["id"], "")
        out.append(d)
    return out


@app.get("/api/stores/{sid}")
def public_store(sid: int):
    with db() as con:
        s = con.execute(
            "SELECT * FROM sellers WHERE id = ? AND status = 'approved'", (sid,)
        ).fetchone()
        if not s:
            raise HTTPException(404, "Mağaza tapılmadı")
        rows = approved_rows(con, sid)

    data = public_store_dict(s, len(rows))
    data["products"] = [public_product_dict(r) for r in rows[:200]]
    return data


# ---------------------------------------------------------------
# Admin
# ---------------------------------------------------------------
class ClickIn(BaseModel):
    seller_id: int = Field(ge=1, le=2**62)
    kind: str = Field(max_length=10)


@app.post("/api/click")
def contact_click(data: ClickIn, request: Request):
    """Eyni adam eyni mağaza üçün gündə bir dəfə sayılır. IP açıq saxlanmır."""
    if data.kind not in ("whatsapp", "call"):
        raise HTTPException(400, "Növ düzgün deyil")
    visitor = sha("click:" + client_ip(request))
    t = time.time()
    with db() as con:
        con.execute("SELECT pg_advisory_xact_lock(hashtext(?))", (visitor,))
        if not con.execute(
            "SELECT 1 FROM sellers WHERE id = ? AND status = 'approved'", (data.seller_id,)
        ).fetchone():
            return {"ok": True}
        if not con.execute(
            "SELECT 1 FROM contact_clicks WHERE seller_id = ? AND visitor = ? AND kind = ? AND at > ?",
            (data.seller_id, visitor, data.kind, t - 86400),
        ).fetchone():
            con.execute(
                "INSERT INTO contact_clicks (seller_id, kind, visitor, at) VALUES (?, ?, ?, ?)",
                (data.seller_id, data.kind, visitor, t),
            )
    return {"ok": True}


@app.get("/api/admin/sellers", dependencies=[Depends(require_admin)])
def admin_sellers(status: Optional[str] = None):
    query = """
        SELECT id, store_name, owner_name, category, phone,
               email, city, address, about, whatsapp, instagram,
               tiktok, status, created_at, home_slots, home_all,
               (SELECT COUNT(*) FROM products p WHERE p.seller_id = sellers.id) AS product_count,
               (SELECT COUNT(*) FROM products p
                WHERE p.seller_id = sellers.id AND p.on_home = 1) AS home_used,
               (SELECT COUNT(*) FROM contact_clicks c
                WHERE c.seller_id = sellers.id AND c.kind = 'whatsapp') AS wa_clicks,
               (SELECT COUNT(*) FROM contact_clicks c
                WHERE c.seller_id = sellers.id AND c.kind = 'call') AS call_clicks,
               (SELECT COUNT(*) FROM contact_clicks c
                WHERE c.seller_id = sellers.id
                  AND c.at > EXTRACT(EPOCH FROM now()) - 2592000) AS month_clicks
        FROM sellers
    """
    args = ()
    if status:
        query += " WHERE status = ?"
        args = (status,)
    query += " ORDER BY id DESC"
    with db() as con:
        rows = con.execute(query, args).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/admin/sellers/{sid}/status", dependencies=[Depends(require_admin)])
def admin_set_status(sid: int, data: StatusIn):
    if data.status not in ("pending", "approved", "rejected"):
        raise HTTPException(400, "Status yanlışdır")
    with db() as con:
        cur = con.execute("UPDATE sellers SET status = ? WHERE id = ?", (data.status, sid))
        updated = cur.rowcount
        if data.status == "rejected":
            # Rədd edilən satıcının açıq sessiyaları bağlanır
            con.execute("DELETE FROM sessions WHERE seller_id = ?", (sid,))
    if updated == 0:
        raise HTTPException(404, "Satıcı tapılmadı")
    return {"ok": True, "status": data.status}


@app.post("/api/admin/sellers/{sid}/home", dependencies=[Depends(require_admin)])
def admin_seller_home(sid: int, data: SellerHomeIn):
    with db() as con:
        s = con.execute("SELECT id FROM sellers WHERE id = ?", (sid,)).fetchone()
        if not s:
            raise HTTPException(404, "Satıcı tapılmadı")
        if data.slots is not None:
            con.execute("UPDATE sellers SET home_slots = ? WHERE id = ?", (data.slots, sid))
        if data.all is not None:
            con.execute("UPDATE sellers SET home_all = ? WHERE id = ?", (1 if data.all else 0, sid))
        row = con.execute("SELECT home_slots, home_all FROM sellers WHERE id = ?", (sid,)).fetchone()
        used = home_used(con, sid)
    return {
        "ok": True,
        "home_slots": row["home_slots"],
        "home_all": bool(row["home_all"]),
        "home_used": used,
    }


@app.post("/api/admin/products/{pid}/home", dependencies=[Depends(require_admin)])
def admin_product_home(pid: int, data: HomeIn):
    with db() as con:
        cur = con.execute("UPDATE products SET on_home = ? WHERE id = ?", (1 if data.on_home else 0, pid))
        updated = cur.rowcount
    if updated == 0:
        raise HTTPException(404, "Məhsul tapılmadı")
    return {"ok": True, "on_home": data.on_home}


@app.get("/api/admin/products", dependencies=[Depends(require_admin)])
def admin_products():
    with db() as con:
        rows = con.execute(
            """SELECT p.*, s.store_name, s.status AS store_status,
                      s.home_all AS store_home_all
               FROM products p JOIN sellers s ON s.id = p.seller_id
               ORDER BY p.id DESC"""
        ).fetchall()
    result = []
    for r in rows:
        item = product_dict(r)
        item["seller_id"] = r["seller_id"]
        item["created_at"] = r["created_at"]
        item["store_status"] = r["store_status"]
        item["store_home_all"] = bool(r["store_home_all"])
        result.append(item)
    return result


@app.delete("/api/admin/products/{pid}", dependencies=[Depends(require_admin)])
def admin_delete_product(pid: int):
    with db() as con:
        old = con.execute(
            "SELECT seller_id, image_url, images, variants FROM products WHERE id = ?", (pid,)
        ).fetchone()
        if not old:
            raise HTTPException(404, "Məhsul tapılmadı")
        con.execute("DELETE FROM products WHERE id = ?", (pid,))
        for u in row_image_urls(old):
            drop_image(con, old["seller_id"], u)
    return {"ok": True}


# ---------------------------------------------------------------
# Səhifələr və statik fayllar
# ---------------------------------------------------------------
def page(name: str):
    file_path = BASE_DIR / name
    if not file_path.is_file():
        raise HTTPException(404, "Səhifə tapılmadı")
    return FileResponse(file_path)


def asset(name: str, media_type: str, headers: Optional[dict] = None):
    file_path = BASE_DIR / name
    if not file_path.is_file():
        raise HTTPException(404, "Fayl tapılmadı")
    return FileResponse(file_path, media_type=media_type, headers=headers)


@app.get("/")
@app.get("/elfa.html")
def home():
    return page("index.html")


@app.get("/admin")
def admin_page():
    return page("admin.html")


@app.get("/seller-register.html")
def seller_page():
    return page("seller-register.html")


@app.get("/reset.html")
def reset_page():
    return page("reset.html")


@app.get("/privacy.html")
def privacy_page():
    return page("privacy.html")


@app.get("/customer.html")
def customer_page():
    return page("customer.html")


@app.get("/customer-bg.webp", include_in_schema=False)
def customer_bg():
    return asset("customer-bg.webp", "image/webp", {"Cache-Control": "public, max-age=86400"})


@app.get("/customer-bg-m.webp", include_in_schema=False)
def customer_bg_m():
    return asset("customer-bg-m.webp", "image/webp", {"Cache-Control": "public, max-age=86400"})


@app.get("/customer-m-top.webp", include_in_schema=False)
def customer_m_top():
    return asset("customer-m-top.webp", "image/webp", {"Cache-Control": "public, max-age=86400"})


@app.get("/customer-m-bottom.webp", include_in_schema=False)
def customer_m_bottom():
    return asset("customer-m-bottom.webp", "image/webp", {"Cache-Control": "public, max-age=86400"})


@app.get("/elfa-logo.svg", include_in_schema=False)
def elfa_logo():
    return asset("elfa-logo.svg", "image/svg+xml", {"Cache-Control": "public, max-age=86400"})


@app.get("/lang.js", include_in_schema=False)
def lang_js():
    return asset("lang.js", "application/javascript", {"Cache-Control": "no-cache"})


@app.get("/i18n.js", include_in_schema=False)
def i18n_js():
    return asset("i18n.js", "application/javascript", {"Cache-Control": "no-cache"})


@app.get("/splash.js", include_in_schema=False)
def splash_js():
    return asset("splash.js", "application/javascript", {"Cache-Control": "no-cache"})


@app.get("/splash/{name}", include_in_schema=False)
def splash_img(name: str):
    if not re.fullmatch(r"splash-\d{3,4}x\d{3,4}\.png", name):
        raise HTTPException(404, "Fayl tapılmadı")
    return asset("splash/" + name, "image/png", {"Cache-Control": "public, max-age=86400"})


@app.get("/manifest.json", include_in_schema=False)
def manifest():
    return asset("manifest.json", "application/manifest+json")


@app.get("/icon-192.png", include_in_schema=False)
def icon_192():
    return asset("icon-192.png", "image/png")


@app.get("/icon-512.png", include_in_schema=False)
def icon_512():
    return asset("icon-512.png", "image/png")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    return asset(
        "sw.js",
        "application/javascript",
        {"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
    )


# Şəkil, CSS və s. üçün: layihə qovluğunda "static" qovluğu yaradın (məs. static/hero.jpg -> /static/hero.jpg)
if (BASE_DIR / "static").is_dir():
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
