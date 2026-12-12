import os
import json
import yaml
import logging
import requests
from typing import Any, Dict
from dotenv import load_dotenv
from pydantic import Field, create_model
from openai import OpenAI

# 1. Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# 2. Загрузка переменных окружения и создание клиента YandexGPT
load_dotenv()

client = OpenAI(
    base_url="https://llm.api.cloud.yandex.net/v1",
    api_key=os.getenv("YANDEX_API_KEY")
)


class UniversalPipeline:
    """Универсальный AI-пайплайн. Работает с ЛЮБЫМ YAML-конфигом."""

    def __init__(self, config_path: str):
        # Сохраняем путь к конфигу — он понадобится для поиска kb.json
        self.config_path = config_path

        # Читаем YAML-конфиг
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)

        self.business_name = self.config["business_name"]
        logging.info(f"🏢 Инициализация пайплайна для: {self.business_name}")

        # Создаём динамическую Pydantic-модель и загружаем базу знаний
        self.LeadModel = self._create_dynamic_model()
        self.kb = self._load_knowledge_base()

    def _load_knowledge_base(self) -> Dict[str, Any]:
        """Загружает базу знаний (kb.json) из той же папки, где лежит config.yaml."""
        kb_file = self.config.get("knowledge_base")
        if not kb_file:
            logging.info("📚 База знаний не указана в конфиге — пропускаем проверку.")
            return {}

        # Ищем kb.json рядом с config.yaml
        config_dir = os.path.dirname(os.path.abspath(self.config_path))
        kb_path = os.path.join(config_dir, kb_file)

        if os.path.exists(kb_path):
            with open(kb_path, "r", encoding="utf-8") as f:
                logging.info(f"📚 База знаний загружена: {kb_path}")
                return json.load(f)
        else:
            logging.warning(f"⚠️ Файл базы знаний не найден: {kb_path}")
            return {}

    def _create_dynamic_model(self):
        """Создаёт Pydantic-модель на лету из схемы в YAML-конфиге."""
        fields = {}
        for field_name, description in self.config["schema"].items():
            # Any — принимаем любой тип данных (строку, число, булево)
            fields[field_name] = (Any, Field(description=description))

        # Убираем пробелы и дефисы из имени класса, чтобы оно было валидным Python-идентификатором
        safe_name = self.business_name.replace(" ", "").replace("-", "")
        return create_model(f"{safe_name}Model", **fields)

    def _validate_against_kb(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Сверяет извлечённые данные с базой знаний."""
        warnings = []

        if not self.kb:
            data["validation_status"] = "no_kb"
            data["kb_warnings"] = "База знаний не подключена"
            return data

        # Проверка марки стали
        if "steel_grade" in data and "valid_steel_grades" in self.kb:
            if data["steel_grade"] not in self.kb["valid_steel_grades"]:
                warnings.append(
                    f"Неизвестная марка стали: '{data['steel_grade']}'. "
                    f"Разрешены: {self.kb['valid_steel_grades']}"
                )

        # Проверка ГОСТа
        if "gost_number" in data and "valid_gosts" in self.kb:
            if data["gost_number"] not in self.kb["valid_gosts"]:
                warnings.append(
                    f"Неизвестный ГОСТ: '{data['gost_number']}'. "
                    f"Разрешены: {self.kb['valid_gosts']}"
                )

        # Проверка типа груза (для логистики)
        if "cargo_type" in data and "valid_cargo_types" in self.kb:
            if data["cargo_type"] not in self.kb["valid_cargo_types"]:
                warnings.append(
                    f"Неизвестный тип груза: '{data['cargo_type']}'. "
                    f"Разрешены: {self.kb['valid_cargo_types']}"
                )

        # Определяем статус валидации
        status = "approved" if not warnings else "requires_manual_review"
        logging.info(f"🔍 Статус валидации: {status}. Предупреждения: {warnings}")

        # Добавляем поля валидации в итоговые данные
        data["validation_status"] = status
        data["kb_warnings"] = "; ".join(warnings) if warnings else "Нет"

        return data

    def process(self, raw_text: str) -> Dict[str, Any]:
        """Главный метод: принимает текст → возвращает структуру."""
        logging.info(f"🔄 Обработка сообщения для {self.business_name}")

        try:
            # 1. Запрос к YandexGPT
            response = client.chat.completions.create(
                model=f"gpt://{os.getenv('YANDEX_FOLDER_ID')}/yandexgpt-lite/latest",
                messages=[
                    {"role": "system", "content": self.config["system_prompt"]},
                    {"role": "user", "content": raw_text}
                ],
                temperature=0.0
            )

            ai_text = response.choices[0].message.content
            ai_text = ai_text.replace("```json", "").replace("```", "").strip()
            logging.debug(f"Сырой ответ ИИ: {ai_text}")

            # 2. Валидация через динамическую Pydantic-модель
            validated = self.LeadModel.model_validate_json(ai_text)
            result = validated.model_dump()
            logging.info(f"✅ Данные извлечены: {list(result.keys())}")

            # 3. Сверка с базой знаний
            result = self._validate_against_kb(result)

            # 4. Отправка в FastAPI
            self._send_to_crm(result)

            return result

        except Exception as e:
            logging.error(f"❌ Ошибка в пайплайне: {e}")
            return {}

    def _send_to_crm(self, data: Dict[str, Any]):
        """Отправка данных в универсальный FastAPI."""
        api_url = "http://127.0.0.1:8000/leads"
        try:
            response = requests.post(api_url, json=data, timeout=5)
            response.raise_for_status()
            logging.info("✅ Данные отправлены в CRM")
        except requests.exceptions.RequestException as e:
            logging.error(f"❌ Ошибка отправки в CRM: {e}")


def run_pipeline(case_name: str, text: str):
    """Удобная функция для запуска пайплайна по имени кейса."""
    config_path = f"cases/{case_name}/config.yaml"
    pipeline = UniversalPipeline(config_path)
    return pipeline.process(text)