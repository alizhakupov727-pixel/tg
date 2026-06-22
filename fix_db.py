import psycopg2

DB_DSN = "postgresql://parsers:avrhggfxDJWf827D@37.151.89.186:59003/parsers"

def get_enum_values():
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    # Исправленный запрос: enumtypid без подчеркивания
    query = """
    SELECT enumlabel 
    FROM pg_enum 
    JOIN pg_type ON pg_enum.enumtypid = pg_type.oid 
    WHERE pg_type.typname = 'sources_types_enum';
    """
    try:
        cur.execute(query)
        labels = cur.fetchall()
        print("✅ Допустимые значения для source_type:")
        if not labels:
            print(" Список пуст или тип называется иначе.")
        for label in labels:
            print(f" - {label[0]}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    get_enum_values()