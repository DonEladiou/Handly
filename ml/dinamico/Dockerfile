FROM python:3.11-slim

# Instalar dependencias del sistema necesarias para OpenCV
RUN apt-get update && apt-get install -y libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*

# Configurar el WORKDIR para que los paths relativos de servidor.py funcionen
WORKDIR /app/ml/dinamico

# Copiar dependencias e instalar
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código del microservicio
COPY . .

# Crear carpeta dummy del frontend para evitar el sys.exit(1) en servidor.py
RUN mkdir -p /app/frontend/dist && echo "Dummy UI" > /app/frontend/dist/index.html

EXPOSE 8000

CMD ["python", "servidor.py"]
