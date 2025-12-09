# backend/Dockerfile

# Usa a versão leve do Python 3.12 (igual ao seu ambiente local)
FROM python:3.12-slim

# Define variáveis de ambiente para o Python não criar arquivos .pyc e logs serem imediatos
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Define diretório de trabalho dentro do container
WORKDIR /app

# Instala dependências do sistema (necessário para alguns pacotes Python)
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala as dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copia o resto do código
COPY . .

# Expõe a porta 8000
EXPOSE 8000

# Comando para rodar a API
# ATENÇÃO: Verifique se seu arquivo principal é main.py e a instância é app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
