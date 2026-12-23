FROM python:3.14-slim

RUN useradd -m safeops
WORKDIR /home/safeops

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=safeops:safeops safeops safeops
COPY --chown=safeops:safeops tests tests
COPY --chown=safeops:safeops evaluation evaluation

USER safeops

CMD ["sh", "-c", "python -m pytest -q && python -m safeops.evaluation evaluation/cases.jsonl"]
