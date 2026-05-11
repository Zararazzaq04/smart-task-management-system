FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["python", "-c", "from app import app, socketio, db; \
     app.app_context().push(); db.create_all(); \
     socketio.run(app, host='0.0.0.0', port=5000)"]
