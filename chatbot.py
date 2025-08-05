#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import logging
import os
from typing import Dict, List, Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "study_plans.json")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    STUDY_PLANS: Dict[str, Dict] = json.load(f)


# Telegram bot token (заполните свой токен здесь или через переменную окружения)
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN_HERE")

SELECT_PROGRAM, ASK_PROFILE, ANSWER_QUESTIONS = range(3)


def build_program_keyboard() -> InlineKeyboardMarkup:
    """Создаёт клавиатуру с вариантами выбора программы."""
    buttons = [
        [InlineKeyboardButton("Искусственный интеллект", callback_data="ai")],
        [InlineKeyboardButton("Управление ИИ‑продуктами", callback_data="ai_product")],
    ]
    return InlineKeyboardMarkup(buttons)


def build_profile_keyboard() -> InlineKeyboardMarkup:
    """Создаёт клавиатуру с вариантами профиля пользователя."""
    buttons = [
        [InlineKeyboardButton("Технический", callback_data="technical")],
        [InlineKeyboardButton("Управленческий", callback_data="management")],
        [InlineKeyboardButton("Смешанный", callback_data="mixed")],
    ]
    return InlineKeyboardMarkup(buttons)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Стартовая команда. Приветствует пользователя и предлагает выбрать программу."""
    await update.message.reply_text(
        "Здравствуйте! Я помогу разобраться, какая из двух магистратур Университета ИТМО подходит вам лучше."
        "\nПожалуйста, выберите программу, которая вас интересует:",
        reply_markup=build_program_keyboard(),
    )
    return SELECT_PROGRAM


async def select_program(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает выбор программы и предлагает выбрать профиль пользователя."""
    query = update.callback_query
    await query.answer()
    program_key = query.data
    context.user_data["program"] = program_key
    program_data = STUDY_PLANS.get(program_key)
    # Кратко опишем программу
    description = program_data.get("description", "")
    await query.edit_message_text(
        f"Вы выбрали программу: {program_data['name']}\n\n"
        f"{description}\n\n"
        "Теперь расскажите, какой у вас профиль. Выберите вариант:",
        reply_markup=build_profile_keyboard(),
    )
    return ASK_PROFILE


async def select_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает выбор профиля и предлагает рекомендации."""
    query = update.callback_query
    await query.answer()
    profile = query.data
    context.user_data["profile"] = profile
    program_key = context.user_data.get("program")
    program_data = STUDY_PLANS.get(program_key, {})
    courses: List[str] = []
    # Выбираем курсы в зависимости от профиля
    if profile == "technical":
        courses = program_data.get("courses", {}).get("technical", [])[:7]
    elif profile == "management":
        courses = program_data.get("courses", {}).get("management", [])[:7]
    else:  # mixed
        tech = program_data.get("courses", {}).get("technical", [])
        mgmt = program_data.get("courses", {}).get("management", [])
        # по три курса из каждой группы
        courses = tech[:3] + mgmt[:3]

    course_list = "\n • ".join(courses)
    await query.edit_message_text(
        f"Отлично! Предлагаемые вам элективные дисциплины:\n"
        f" • {course_list}\n\n"
        "Теперь вы можете задать вопросы по программе: например, стоимость, длительность, язык обучения, наличие общежития, карьерные роли и т.д. "
        "Отправьте свой вопрос текстом. Чтобы завершить диалог, введите /cancel."
    )
    return ANSWER_QUESTIONS


def answer_from_program(program_data: Dict[str, Any], question: str) -> str:
    """Очень простая маршрутизация вопросов по ключевым словам."""
    q = question.lower()
    # Стоимость
    if any(word in q for word in ["стоимость", "цена", "сколько стоит"]):
        return f"Стоимость контрактного обучения: {program_data['cost_per_year']} в год."
    # Длительность
    if "длительность" in q or "сколько лет" in q:
        return f"Длительность программы: {program_data['duration']}."
    # Язык
    if "язык" in q:
        return f"Язык обучения: {program_data['language']}."
    # Общежитие
    if "общежит" in q:
        return f"Наличие общежития: {program_data['dorm']}."
    # Военный учебный центр
    if "военный" in q or "воен" in q:
        return f"Наличие военного учебного центра: {program_data['military_training']}."
    # Карьерные роли
    if any(word in q for word in ["карьера", "роль", "позиции", "кем работать"]):
        roles = program_data.get("career_roles", [])
        role_lines = [f"– {r['role']}: {r['description']}" for r in roles]
        return "Позиции, на которые могут претендовать выпускники:\n" + "\n".join(role_lines) + "\n" + f"Средний доход: {program_data['salary_range']}."
    # Курсы
    if "курс" in q or "дисциплин" in q:
        tech = program_data.get("courses", {}).get("technical", [])
        mgmt = program_data.get("courses", {}).get("management", [])
        return ("Технические дисциплины:\n" + "\n".join([f"• {c}" for c in tech]) +
                "\n\nУправленческие дисциплины:\n" + "\n".join([f"• {c}" for c in mgmt]))
    # Дополнительные возможности
    if "возможност" in q or "опцион" in q or "дополн" in q:
        opts = program_data.get("additional_opportunities", [])
        return "Дополнительные возможности: " + ", ".join(opts) + "."
    return "Извините, я не смог распознать ваш вопрос. Попробуйте сформулировать его иначе или задайте другой."  # noqa: E501


async def answer_questions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отвечает на вопросы пользователя по выбранной программе."""
    program_key = context.user_data.get("program")
    program_data = STUDY_PLANS.get(program_key, {})
    question = update.message.text
    answer = answer_from_program(program_data, question)
    await update.message.reply_text(answer)
    return ANSWER_QUESTIONS


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Завершает диалог."""
    await update.message.reply_text(
        "Спасибо за обращение! Если появятся новые вопросы, запускайте бота снова через /start."
    )
    return ConversationHandler.END


def main() -> None:
    """Запускает бота."""
    logging.basicConfig(level=logging.INFO)
    application = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            SELECT_PROGRAM: [CallbackQueryHandler(select_program)],
            ASK_PROFILE: [CallbackQueryHandler(select_profile)],
            ANSWER_QUESTIONS: [MessageHandler(filters.TEXT & ~filters.COMMAND, answer_questions)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    application.add_handler(conv_handler)

    # Запускаем бота
    application.run_polling()


if __name__ == "__main__":
    main()