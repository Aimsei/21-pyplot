FROM pgvector/pgvector:pg16

COPY deploy/docker/init-db.sql /docker-entrypoint-initdb.d/01-extensions.sql

EXPOSE 5432
