import requests
import json
import time
from io import BytesIO

TOKEN = "8206500144:AAE0d33TCI3hXtDqfIU-Msi17n5Kr760vfs"  # Ваш токен
GROUP_ID = -1002720457461  # ID вашей группы
BASE_URL = f"https://api.telegram.org/bot{TOKEN}"

DATA_FILE = "data.json"

# Загружаем или создаем данные
try:
    with open(DATA_FILE, "r") as f:
        data = json.load(f)
except:
    data = {"users": {}}

OFFSET = None
CONSTRUCTIONS = {"Высокая": 400_000, "Средняя": 250_000}

HIGH_CITIES = {
    "Арзамас": "/gps 7>3>1",
    "Лыткарино": "/gps 7>3>2",
    "Южный": "/gps 7>3>3",
    "Нижегородск": "/gps 7>3>4"
}

MEDIUM_CITIES = {
    "Гарель 1": "/gps 7>2>3",
    "Гарель 2": "/gps 7>2>4",
    "Батырево 1": "/gps 7>2>1",
    "Батырево 2": "/gps 7>2>2"
}

def send_message(chat_id, text, reply_markup=None):
    data_send = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        data_send["reply_markup"] = json.dumps(reply_markup)
    requests.post(BASE_URL + "/sendMessage", data=data_send)

def send_photo(chat_id, photo_bytes, caption=None):
    files = {"photo": photo_bytes}
    data_send = {"chat_id": chat_id}
    if caption:
        data_send["caption"] = caption
        data_send["parse_mode"] = "HTML"
    requests.post(BASE_URL + "/sendPhoto", data=data_send, files=files)

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def create_report(uid):
    u = data["users"][uid]
    total_bank = u.get("total_bank", 0)
    report = f"""📋 <b>Отчёт СК SAMOGON</b>

👤 Nick_Name: {u.get("nick_name","-")}
🏗 Вид стройки: {u.get("construction_type","-")}
💰 Банк: {u.get("bank","-")}
⏱ Время КД: {u.get("cd_time","-")}
💵 Заработок: {CONSTRUCTIONS.get(u.get("construction_type"),0):,} вирт
🏦 Общий банк: {total_bank:,} вирт
"""
    return report

def rating_text():
    users = data["users"]
    top3 = sorted(users.items(), key=lambda x: x[1].get("total_bank",0), reverse=True)[:3]
    text = "🏆 <b>Рейтинг СК SAMOGON</b>\n\n"
    emojis = ["🥇", "🥈", "🥉"]
    for i, (uid, u) in enumerate(top3):
        high = u.get("high_count",0)
        medium = u.get("medium_count",0)
        total = u.get("total_bank",0)
        text += f"{emojis[i]} {u.get('nick_name','-')} | 🟩{high} 🟨{medium} | 💰 {total:,} вирт\n"
    if not top3:
        text += "Пока нет данных"
    return text

def main_menu():
    return {"inline_keyboard":[
        [{"text":"🟩 Сдать отчёт","callback_data":"report"}],
        [{"text":"🟪 Взять стройку","callback_data":"take"}],
        [{"text":"🟨 Рейтинг","callback_data":"rating"}]
    ]}

def back_button():
    return {"inline_keyboard":[
        [{"text":"🔙 Назад","callback_data":"back"}]
    ]}

def city_buttons(construction_type):
    kb = []
    cities = HIGH_CITIES if construction_type=="Высокая" else MEDIUM_CITIES
    for city in cities:
        kb.append([{"text":city,"callback_data=f"city_{city}"}])
    kb.append([{"text":"🔙 Назад","callback_data":"back"}])
    return {"inline_keyboard": kb}

# Основной цикл бота
while True:
    try:
        updates = requests.get(BASE_URL + "/getUpdates", params={"offset": OFFSET, "timeout":5}).json()
        for u in updates["result"]:
            OFFSET = u["update_id"] + 1
            if "message" in u:
                msg = u["message"]
                uid = msg["from"]["id"]
                text = msg.get("text")
                photo = msg.get("photo")
            elif "callback_query" in u:
                cb = u["callback_query"]
                uid = cb["from"]["id"]
                text = cb["data"]
                photo = None
            else:
                continue

            if uid not in data["users"]:
                data["users"][uid] = {"step": "start", "total_bank":0, "high_count":0, "medium_count":0}

            user = data["users"][uid]

            # /start
            if text == "/start":
                user["step"]="start"
                send_message(uid,"🏗 Добро пожаловать в СК SAMOGON", main_menu())
                save_data()
                continue

            # Кнопки
            if text == "report":
                user["step"]="waiting_nick"
                send_message(uid,"Введите ваш Nick_Name:", back_button())
                continue

            if text == "take":
                send_message(uid,"Выберите тип стройки:", {"inline_keyboard":[
                    [{"text":"Высокая","callback_data":"high"}],
                    [{"text":"Средняя","callback_data":"medium"}],
                    [{"text":"🔙 Назад","callback_data":"back"}]
                ]})
                continue

            if text == "rating":
                send_message(uid,rating_text(), back_button())
                continue

            if text == "back":
                user["step"]="start"
                send_message(uid,"Главное меню:", main_menu())
                continue

            # Шаги по отчёту
            if user.get("step")=="waiting_nick":
                user["nick_name"]=text
                user["step"]="waiting_construction"
                send_message(uid,"Выберите вид стройки:", {"inline_keyboard":[
                    [{"text":"Высокая","callback_data":"high_report"}],
                    [{"text":"Средняя","callback_data":"medium_report"}],
                    [{"text":"🔙 Назад","callback_data":"back"}]
                ]})
                save_data()
                continue

            if user.get("step")=="waiting_construction":
                if text=="high_report":
                    user["construction_type"]="Высокая"
                elif text=="medium_report":
                    user["construction_type"]="Средняя"
                else:
                    continue
                user["step"]="waiting_bank"
                send_message(uid,"Введите банковский счёт:", back_button())
                continue

            if user.get("step")=="waiting_bank":
                user["bank"]=text
                user["step"]="waiting_cd"
                send_message(uid,"Введите время КД:", back_button())
                continue

            if user.get("step")=="waiting_cd":
                user["cd_time"]=text
                user["step"]="waiting_photo"
                send_message(uid,"Пришлите скриншот (фото):", back_button())
                continue

            if user.get("step")=="waiting_photo" and photo:
                # Берём самое большое фото
                file_id = photo[-1]["file_id"]
                f = requests.get(BASE_URL+f"/getFile?file_id={file_id}").json()
                file_path = f["result"]["file_path"]
                img = requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{file_path}").content
                # Добавляем зарплату
                salary = CONSTRUCTIONS.get(user["construction_type"],0)
                user["total_bank"]=user.get("total_bank",0)+salary
                if user["construction_type"]=="Высокая":
                    user["high_count"]=user.get("high_count",0)+1
                else:
                    user["medium_count"]=user.get("medium_count",0)+1
                # Отчёт
                report_text = create_report(uid)
                send_message(uid,"✅ Ваш отчёт готов")
                send_photo(uid, BytesIO(img), caption=report_text)
                send_photo(GROUP_ID, BytesIO(img), caption=report_text)
                user["step"]="start"
                send_message(uid,"Главное меню:", main_menu())
                save_data()
                continue

    except Exception as e:
        print("Ошибка:", e)
        time.sleep(2)