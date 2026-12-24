FROM python:3.12 AS requirements_stage

WORKDIR /wheel

RUN python -m pip install --user uv

COPY ./pyproject.toml \
  ./uv.lock \
  /wheel/

RUN python -m uv export --format requirements.txt --output-file requirements.txt --no-hashes --no-dev

RUN python -m pip wheel --wheel-dir=/wheel --no-cache-dir --requirement ./requirements.txt

RUN python -m uv tool run --no-cache --from nb-cli nb generate -f /tmp/bot.py


FROM python:3.12-slim

WORKDIR /app

ENV TZ=Asia/Shanghai
ENV PYTHONPATH=/app

RUN apt-get update \
  && apt-get install -y --no-install-recommends fontconfig fonts-noto-cjk \
  && fc-cache -f \
  && rm -rf /var/lib/apt/lists/*

COPY --from=requirements_stage /tmp/bot.py /app

COPY --from=requirements_stage /wheel /wheel

RUN pip install --no-cache-dir --no-index --find-links=/wheel /wheel/*.whl \
  && rm -rf /wheel

COPY . /app/

CMD ["python", "bot.py"]

