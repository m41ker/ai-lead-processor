from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import Literal, Optional
import csv
import os

# --- Схема данных: как должен выглядеть лид ---
class LeadCreate(BaseModel):
    name: str = Field(description="Имя клиента")
    phone: str = Field(description="Номер телефона")
    status: Literal["горячий", "тёплый", "холодный", "срочный"] = Field(description="Статус лида")
    notes: Optional[str] = Field(default=None, description="Заметки")

class LeadResponse(BaseModel):
    name: str
    phone: str
    status: str
    notes: Optional[str] = None

# --- Само приложение ---
app = FastAPI(title="Мини-CRM API", version="1.0.0")

CSV_FILE = "leads.csv"

def ensure_csv():
    """Создаёт файл с заголовками, если его ещё нет."""
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["name", "phone", "status", "notes"])

@app.post("/leads", response_model=LeadResponse)
def create_lead(lead: LeadCreate):
    ensure_csv()
    with open(CSV_FILE, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([lead.name, lead.phone, lead.status, lead.notes or ""])
    return lead

@app.get("/leads", response_model=list[LeadResponse])
def get_leads():
    ensure_csv()
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

@app.get("/leads/urgent", response_model=list[LeadResponse])
def get_urgent_leads():
    ensure_csv()
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        return [row for row in csv.DictReader(f) if row["status"] == "срочный"]

# Импортируй HTTPException и Path в самом верху файла!
from fastapi import HTTPException, Path

# Разрешённые статусы вынесем в переменную, чтобы не дублировать
ALLOWED_STATUSES = ["горячий", "тёплый", "холодный", "срочный"]

@app.get("/leads/{status}", response_model=list[LeadResponse])
def get_leads_by_status(
    status: str = Path(..., description="Статус лида для фильтрации")
):
    # 1. Проверяем: а вообще существует ли такой статус?
    if status not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Неизвестный статус '{status}'. Разрешены: {ALLOWED_STATUSES}"
        )

    # 2. Если статус нормальный — читаем CSV и фильтруем
    ensure_csv()
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        return [row for row in csv.DictReader(f) if row["status"] == status]