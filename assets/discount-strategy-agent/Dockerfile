FROM python:3.11-slim

WORKDIR /home/user/app

# Copy and install the vendor wheel first (absolute path avoids pip cwd issues)
COPY vendor/ ./vendor/
RUN pip install --no-cache-dir ./vendor/sap_cloud_sdk-0.14.1.dev20260504+contribs.sapphire.internal.testing.1e17c9a-py3-none-any.whl

# Copy requirements and install remaining deps (strip the vendor line to avoid re-resolving file: URL)
COPY requirements.txt .
RUN grep -v 'sap-cloud-sdk' requirements.txt > requirements-no-vendor.txt \
    && pip install --no-cache-dir -r requirements-no-vendor.txt

# Copy application code
COPY app/ ./

EXPOSE 5000

CMD ["python", "main.py"]
