FROM ubuntu:24.04

ARG QUEUE_UID=1004
ARG QUEUE_GID=1004

RUN groupadd --gid "${QUEUE_GID}" queue-user && \
    useradd --uid "${QUEUE_UID}" \
            --gid "${QUEUE_GID}" \
            -m -d /queue-system queue-user

COPY --chown=queue-user:queue-user . /queue-system/

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        python3 \
        vim && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /queue-system/scripts
USER queue-user

RUN ./initialize.py
