FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .
COPY guardrails.py .
COPY scoring.py .
COPY signals.py .
COPY signals_config.py .
COPY normalization/ ./normalization/

# Copy dataset
COPY dataset/ ./dataset/

# Create output directory
RUN mkdir -p output

# Run the application with the specified command
CMD ["python3", "main.py", "--client", "dataset/competitor_a_products.csv", "--competitor", "dataset/competitor_b_products.csv", "--output", "output/result.json", "--min-confidence", "0.5", "--sample-size", "50"]
