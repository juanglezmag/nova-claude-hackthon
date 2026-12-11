# Build from the repo root so the image can include the dataset kit:
#   docker build -f backend/Dockerfile -t api .
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
# Same layout as the repo (app/ next to kit_hackathon_networking/), so app.platform.paths.KIT_DIR works in both.
COPY kit_hackathon_networking/csv ./kit_hackathon_networking/csv
COPY kit_hackathon_networking/json ./kit_hackathon_networking/json
COPY kit_hackathon_networking/prompt_entrevista.txt ./kit_hackathon_networking/
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
