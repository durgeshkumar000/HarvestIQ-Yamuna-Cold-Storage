FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Verify the package builds and passes all automated tests cleanly
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]
