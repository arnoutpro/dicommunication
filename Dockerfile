# Stage 1 builds wheels for every requirement. The full image has a compiler; the slim one does not. A few
# dependencies (py7zr's inflate64, pybcj and pyppmd) have no prebuilt wheel for the newest Python yet, and
# without a compiler `pip install` fails on them ("No such file or directory: 'gcc'"). No apt-get needed.
# Python 3.12, like the Windows and macOS installers: python-gdcm and Pillow publish no Linux wheels for 3.15 yet.
FROM python:3.13-bookworm AS wheels
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DICOMM_DATA_DIR=/app/data \
    PORT=8080

WORKDIR /app

# BusyBox ping is a static binary, so the image does not need apt-get.
# Debian mirrors often fail during `docker compose --build` (exit code 100).
COPY --from=busybox:1.37.0-uclibc /bin/busybox /usr/local/bin/ping

COPY requirements.txt .
# Install from the wheels of stage 1 only (a bind mount, so they leave no layer behind in the image).
RUN --mount=type=bind,from=wheels,source=/wheels,target=/wheels \
    pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt

COPY app ./app
COPY LICENSE THIRD-PARTY-NOTICES.txt /app/
RUN mkdir -p /app/data

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]

LABEL org.opencontainers.image.title="Dicommunication" \
      org.opencontainers.image.description="Low-code DICOM communication validator and PACS admin toolkit" \
      org.opencontainers.image.source="https://github.com/arnoutpro/dicommunication" \
      org.opencontainers.image.licenses="LicenseRef-Dicommunication"
