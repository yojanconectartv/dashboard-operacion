#!/bin/bash
# Pruebas SQL: levanta un Postgres desechable, carga el stub de Supabase, el esquema y los casos.
set -e
DIR=$(cd "$(dirname "$0")" && pwd)
SQL=$(cd "$DIR/.." && pwd)
PGBIN=/usr/lib/postgresql/16/bin
TMP=$(mktemp -d /tmp/razones-pg.XXXX)
chown postgres "$TMP"
RUN="runuser -u postgres --"
$RUN $PGBIN/initdb -D "$TMP/data" -A trust -U postgres >/dev/null
$RUN $PGBIN/pg_ctl -D "$TMP/data" -o "-k $TMP -p 54329 -c listen_addresses=''" -l "$TMP/log" -w start >/dev/null
trap '$RUN $PGBIN/pg_ctl -D "$TMP/data" -m immediate stop >/dev/null; rm -rf "$TMP"' EXIT
P="psql -h $TMP -p 54329 -U postgres -X -q -v ON_ERROR_STOP=1 -o /dev/null -d postgres"
$P -f "$DIR/stub_supabase.sql"
for f in "$SQL/schema.sql" "$SQL"/mantenimiento.sql; do [ -f "$f" ] && $P -f "$f"; done
$P -f "$DIR/casos.sql"
echo "TODAS LAS PRUEBAS SQL OK"
