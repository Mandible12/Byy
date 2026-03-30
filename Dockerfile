FROM python:3.9-slim

# Указываем рабочую папку
WORKDIR /app

# Копируем требования и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем ВЕСЬ код в папку /app
COPY . .

# Запускаем файл. Убедитесь, что имя bot.py совпадает с вашим файлом!
CMD ["python", "bot.py"]