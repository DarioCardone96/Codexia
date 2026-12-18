# Image of the sandbox: the only place where untrusted code is executed.
# A new container is created for every run and destroyed right after.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir "pytest>=8.0,<9.0"

# Unprivileged user: the code never runs as root.
RUN useradd --create-home --uid 10001 runner \
    && mkdir /work && chown runner:runner /work

COPY run_tests.py /runner/run_tests.py

USER runner
WORKDIR /work

ENTRYPOINT ["python", "/runner/run_tests.py"]
