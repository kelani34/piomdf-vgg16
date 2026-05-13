FROM python:3.11-slim

# Set working directory inside container
WORKDIR /piomdf

# Install system dependencies
RUN apt-get update && apt-get install -y \
    upx-ucl \
    file \
    binutils \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code for non-mounted runs and validate package import.
COPY piomdf ./piomdf
COPY app.py pyproject.toml README.md ./
RUN python -c "import piomdf; print(piomdf.__version__)"

# Create internal directory structure
RUN mkdir -p /piomdf/samples/PE/malware \
             /piomdf/samples/PE/benign \
             /piomdf/samples/ELF/malware \
             /piomdf/samples/ELF/benign \
             /piomdf/samples/APK/malware \
             /piomdf/samples/APK/benign \
             /piomdf/images/PE/malware \
             /piomdf/images/PE/benign \
             /piomdf/images/ELF/malware \
             /piomdf/images/ELF/benign \
             /piomdf/images/APK/malware \
             /piomdf/images/APK/benign \
             /piomdf/notebooks \
             /piomdf/results \
             /piomdf/figures \
             /piomdf/models

# Default command drops into bash
CMD ["/bin/bash"]
