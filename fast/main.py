from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from services.redis_service import add_visit, get_visits, redis_available

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_SIZE = 5 * 1024 * 1024
SIGNATURES = {b"\x89PNG\r\n\x1a\n": ".png", b"\xff\xd8\xff": ".jpg"}

app = FastAPI(title="FastAPI CRUD")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


class Item(BaseModel):
    name: str
    description: str


class User(BaseModel):
    name: str
    items: list[Item] = []


items: list[Item] = []


def check_id(item_id: int):
    if item_id < 0 or item_id >= len(items):
        raise HTTPException(status_code=404, detail="Item not found")


@app.post("/items/", response_model=Item)
def create_item(item: Item):
    items.append(item)
    return item


@app.get("/items/", response_model=list[Item])
def read_items():
    return items


@app.get("/items/{item_id}", response_model=Item)
def read_item(item_id: int):
    check_id(item_id)
    return items[item_id]


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, item: Item):
    check_id(item_id)
    items[item_id] = item
    return item


@app.delete("/items/{item_id}", response_model=Item)
def delete_item(item_id: int):
    check_id(item_id)
    return items.pop(item_id)


def render(request: Request, message: str = "", status: int = 200):
    files = sorted(p.name for p in UPLOAD_DIR.iterdir() if p.suffix in (".png", ".jpg"))
    return templates.TemplateResponse(
        request, "index.html",
        {"items": items, "files": files, "message": message,
         "redis_ok": redis_available(), "visits": get_visits()},
        status_code=status,
    )


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    add_visit()
    return render(request)


@app.post("/upload", response_class=HTMLResponse)
def upload(request: Request, file: UploadFile = File(...)):
    data = file.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        return render(request, "Файл больше 5 МБ.", 413)
    ext = next((e for s, e in SIGNATURES.items() if data.startswith(s)), None)
    if ext is None:
        return render(request, "Можно загружать только PNG или JPG.", 400)
    name = uuid4().hex + ext
    (UPLOAD_DIR / name).write_bytes(data)
    return render(request, f"Файл сохранён: {name}")


users: list[User] = [
    User(name="Анна", items=[
        Item(name="Ноутбук", description="Для учёбы"),
        Item(name="Рюкзак", description="Чёрный, 20 литров"),
    ]),
]


@app.post("/users/", response_model=User)
def create_user(user: User):
    users.append(user)
    return user


@app.get("/users/{user_id}", response_class=HTMLResponse)
def user_page(request: Request, user_id: int):
    if user_id < 0 or user_id >= len(users):
        raise HTTPException(status_code=404, detail="User not found")
    return templates.TemplateResponse(request, "user.html", {"user": users[user_id]})
