from flask import Flask, request, jsonify
import requests
from datetime import datetime, timedelta
import threading
import time

app = Flask(__name__)

# Настройки
TELEGRAM_BOT_TOKEN = "8504942221:AAHSVjD-a7ZXClVgYd0xKDUIAb8VjsKMOTc"
TELEGRAM_CHAT_ID = "-1003343055006"
MEGAFON_API_TOKEN = "eyJhbGciOiJSUzI1NiIsImtpZCI6IjF6b3p5cFF6djFhWElOcnNicXlXX1VHdW1wajdLVVpxeUpsRjdBQkF1dGsiLCJ0eXAiOiJKV1QifQ.eyJqdGkiOiJjZjZkNjNkMi0yYzYyLTQ5YTctODYxOC1lZWM2NzA5ZWNkYjMiLCJzaWQiOiI3OTc5YTUyNy0yMTliLTQwMTEtYThlZS04MWVhOTRmZDU2ZWUiLCJpc3MiOiJodHRwczovL3Nzby5jcC5tZWdhZm9uLnJ1IiwiYXVkIjpbImh0dHBzOi8vYmlsbGluZy1hcGkuY3AubWVnYWZvbi5ydSIsImh0dHBzOi8vZGF0YS1hcGkuY3AubWVnYWZvbi5ydSIsImh0dHBzOi8vY2FsbGFwaS5jcC5tZWdhZm9uLnJ1IiwiaHR0cHM6Ly9zaW1wbGUtYXBpLmNwLm1lZ2Fmb24ucnUiXSwic3ViIjoiQ29tYWdpY0RCfGNvbWFnaWN8NjQ4MTY0fDM2MzIwIiwic3ViZCI6eyJhcHBfaWQiOjY0ODE2NCwidXNlcl9pZCI6MzYzMjAsImxvZ2luIjoiQVBJQHN5c3RlbS52YXRzNjQ4MTY0LmNwLm1lZ2Fmb24ucnUiLCJpc19zeXN0ZW0iOmZhbHNlfSwiY2xpZW50X2lkIjoiaHR0cHM6Ly9zaW1wbGUtYXBpLmNwLm1lZ2Fmb24ucnUiLCJpYXQiOjE3NjM5OTE3NDAsImFjdCI6eyJjbGllbnRfaWQiOiJodHRwczovL3NpbXBsZS1hcGkuY3AubWVnYWZvbi5ydSJ9LCJleHAiOjQ5MTc1OTE3NDB9.cIHw0EXh92wnmKaCJHFqx51cXJtctY1OG71fTZ7BKQwr6eFnwn6fFLSlJlxfewMYlpNSIE9EOFFh8cgj2qC5mWlGUB8dn2vLJw19pcIOxxx155uvAHkRw-CPfHNHUQbQD3e7RXH7coWz6ghSkxlAY9ww0Fjyn7XQXHkotpA3LmLzY18gNSKO9R27KdEz7143gY3JdiEUtnXDMNmGKiDvmG0F0U7SuTNaAKrPnmn2Sgmi6XW6xyO2h77PIIUhcKtAvkYXk2Si49m9zUCLqUUUA5VbIMdIDGun7bDSpQc7q6B_-Ix6ZD5MXAOyCY71RcJLTyIppTdIXo4S3i2A8GSIaJzEq5AwV9AioZ01Yxro8lI8z5bkN9eJg3R4vj3Y3rOaLMZPTIA_vuMwq05JwGCZx2q9EtU8MrpYSUhmItjBI0znserGJAT3PptM2iXu8k-Ye7Xq0_X8sx12sThDiwOr5-AtSw5rW0cYJ8zBzynwfGIYBr1oPZy2dQkDcDySVO-g8G_bkrgnwt8W1bttmZ_zo3Ua6Mr-kCXMm7ezgwdB5pQPJzfmDvskLO6AVIe3ZaE_1JmMOy8LqFxwiZ6eLAX7khaBBbAuy6yIFWEx2R7TuyeFuYc7ArPxfm6Y7KzZuGBT_81wvoPJfNUwGeJh5EGuYDyxq3LOP4z-zH1ClNOJFqU"
ATS_ID = "vats648164"

# Хранилище пропущенных звонков
missed_calls = {}

def send_telegram_message(phone, call_time):
    """Отправка уведомления в Telegram"""
    message = f"""🔴 ПРОПУЩЕННЫЙ ЗВОНОК

Номер: {phone}
Время звонка: {call_time}
Прошло: 15 минут
Статус: Не перезвонили

⚠️ Требуется связаться с клиентом!"""
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message
    }
    
    try:
        response = requests.post(url, json=data)
        if response.status_code == 200:
            print(f"✅ Уведомление отправлено для {phone}")
        else:
            print(f"❌ Ошибка отправки: {response.text}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

def check_callback(phone, call_id):
    """Проверка, был ли обратный звонок"""
    time.sleep(15 * 60)  # Ждём 15 минут
    
    if call_id in missed_calls:
        # Проверяем, не было ли звонка на этот номер
        if not missed_calls[call_id].get('called_back', False):
            call_time = missed_calls[call_id]['time']
            send_telegram_message(phone, call_time)
        
        # Удаляем из списка
        del missed_calls[call_id]

@app.route('/webhook', methods=['POST'])
def webhook():
    """Обработчик вебхуков от Мегафон АТС"""
    try:
        data = request.json
        print(f"Получен вебхук: {data}")
        
        event_type = data.get('event')
        phone = data.get('phone', 'Неизвестно')
        call_id = data.get('call_id', str(time.time()))
        
        # Пропущенный входящий звонок
        if event_type == 'MISSED':
            call_time = datetime.now().strftime('%H:%M')
            missed_calls[call_id] = {
                'phone': phone,
                'time': call_time,
                'called_back': False
            }
            
            # Запускаем таймер на 15 минут
            thread = threading.Thread(target=check_callback, args=(phone, call_id))
            thread.daemon = True
            thread.start()
            
            print(f"📞 Пропущенный звонок от {phone} в {call_time}")
        
        # Исходящий или входящий звонок - отмечаем что связались
        elif event_type in ['OUTCALL', 'INCALL', 'ANSWERED']:
            # Ищем этот номер в пропущенных
            for call_id, call_data in list(missed_calls.items()):
                if call_data['phone'] == phone:
                    missed_calls[call_id]['called_back'] = True
                    print(f"✅ Перезвонили на {phone}")
        
        return jsonify({"status": "ok"}), 200
    
    except Exception as e:
        print(f"Ошибка обработки вебхука: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Проверка работоспособности"""
    return jsonify({
        "status": "running",
        "missed_calls_count": len(missed_calls)
    }), 200

if __name__ == '__main__':
    print("🚀 Сервер запущен!")
    print(f"📱 Уведомления отправляются в канал: {TELEGRAM_CHAT_ID}")
    app.run(host='0.0.0.0', port=5000)
