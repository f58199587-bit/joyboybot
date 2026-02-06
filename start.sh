#!/bin/bash
if [ -n "$DB_KEY_FILE" ] && [ -f "$DB_KEY_FILE" ]; then
    db_key=$(cat "$DB_KEY_FILE")
else
    read -s -p "Masukkan Kunci Enkripsi Database: " db_key
    echo
fi

uv run python -m src --key "$db_key" --env .env
