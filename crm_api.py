from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal, Optional
import csv
import os

# 1. Pydantic-модель для валидации входящих данных (как в прошлом объяснении)
class LeadCreate(BaseModel):
    name: str = Field(description="Имя клиента")
    phone: str = Field(description="Номер телефона")
    status: Literal["горячий", "тёплый", "холодный", "срочный"] = Field(description="Статус лида")
    notes: Optional[str] = Field(default=None, description="Заметки")

# 2. Pydantic-модель для ответа (чтобы не отдавать лишнего)
class LeadResponse(BaseModel):
    name: str
    phone: str
    status: str
    notes: Optional[str] = None

# 3. Создаём FastAPI-приложение
app = FastAPI(
    title="Мини-CRM API",
    description="API для управления лидами с валидацией через Pydantic",
    version="1.0.0"
)

CSV_FILE = "leads.csv"

# Вспомогательная функция: создать CSV, если его нет
def ensure_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["name", "phone", "status", "notes"])

# Эндпоинт 1: Добавить нового лида (POST)
@app.post("/leads", response_model=LeadResponse)
def create_lead(lead: LeadCreate):
    ensure_csv()
    # Pydantic уже проверил данные! Мы уверены, что lead.status валидный
    with open(CSV_FILE, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([lead.name, lead.phone, lead.status, lead.notes or ""])
    return lead

# Эндпоинт 2: Получить всех лидов (GET)
@app.get("/leads", response_model=list[LeadResponse])
def get_leads():
    ensure_csv()
    leads = []
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            leads.append(row)
    return leads

# Эндпоинт 3: Получить только срочных лидов (GET с фильтром)
@app.get("/leads/urgent", response_model=list[LeadResponse])
def get_urgent_leads():
    ensure_csv()
    urgent = []
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["status"] == "срочный":
                urgent.append(row)
    return urgent