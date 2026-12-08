# Apify Python 3.13 lightweight runtime (zero browser, 512 MB RAM friendly)
FROM apify/actor-python:3.13

COPY requirements.txt ./

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . ./

RUN python -m compileall -q src

CMD ["python", "-m", "src"]
