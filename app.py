from flask import Flask, request, jsonify
import requests
from datetime import datetime, timedelta
import threading
import time

app = Flask(__name__)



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
