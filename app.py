from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

API_KEY = "AQVN1l7uySi36iDMhViRaGeo_BVQzyTOHEDwNOme"
FOLDER_ID = "b1gbcv85lken6q2daqlq"  # обязательно с буквой l!

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'audio' not in request.files:
        return jsonify({"error": "Файл не найден"}), 400

    file = request.files['audio']
    duration = float(request.form.get('duration', 10))
    audio_data = file.read()

    url = "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize"
    headers = {"Authorization": f"Api-Key {API_KEY}"}
    params = {
        "folderId": FOLDER_ID,
        "lang": "ru-RU",
        "format": "lpcm",
        "sampleRateHertz": 16000
    }

    try:
        response = requests.post(url, headers=headers, params=params, data=audio_data)

        if response.status_code != 200:
            return jsonify({"error": f"Яндекс: {response.text}"}), 500

        result = response.json()
        real_text = result.get('result', '')
        if not real_text:
            real_text = "(Ничего не распознано)"

    except Exception as e:
        return jsonify({"error": f"Питон: {str(e)}"}), 500

    # --- АНАЛИЗ РЕЧИ ---
    words = real_text.lower().split()
    word_count = len(words)

    parasite_words = ["ну", "как", "бы", "вот", "это", "типа", "значит", "короче", "в общем", "кстати", "вообще"]
    parasite_count = sum(1 for w in words if w.strip('.,!?') in parasite_words)

    # Темп речи
    if duration > 0:
        words_per_min = round(word_count / (duration / 60))
    else:
        words_per_min = word_count

    # Оценка темпа
    if words_per_min < 90:
        rating = "Слишком медленно"
        advice = "Старайся говорить чуть быстрее. Норма — 120–150 слов в минуту."
    elif words_per_min > 170:
        rating = "Слишком быстро"
        advice = "Сбавь темп, делай небольшие паузы."
    else:
        rating = "Отлично"
        advice = "Хороший темп речи! Так держать."

    # Оценка за слова-паразиты
    if parasite_count >= 3:
        rating = "Есть над чем поработать"
        advice = "Слишком много слов-паразитов. Попробуй их убрать."

    # --- АНАЛИЗ ПАУЗ (упрощённый, по длительности и темпу) ---
    # Если темп слишком низкий, значит были большие паузы
    if words_per_min < 80 and word_count > 1:
        pause_count = 1
        pause_advice = "В речи были длительные паузы. Старайся читать плавнее."
    else:
        pause_count = 0
        pause_advice = "Паузы в норме."

    return jsonify({
        "status": "success",
        "recognized_text": real_text,
        "word_count": word_count,
        "parasite_count": parasite_count,
        "words_per_min": words_per_min,
        "pause_count": pause_count,
        "rating": rating,
        "advice": advice + " " + pause_advice
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)