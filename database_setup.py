import pandas as pd
import sqlite3
import os

print("Iniciando la configuración de la base de datos...")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_PATH = os.path.join(BASE_DIR, 'dashboard_data.db')

# Diccionario de archivos CSV, incluyendo los nuevos
csv_files = {
    'survey_01': os.path.join(DATA_DIR, '01survey.csv'),
    'survey_02': os.path.join(DATA_DIR, '02survey.csv'),
    'users': os.path.join(DATA_DIR, '01 users1.csv'),
    'assignments_01': os.path.join(DATA_DIR, '01 assignament.csv'), # NUEVO
    'assignments_02': os.path.join(DATA_DIR, '02 assignament.csv'), # NUEVO
    'forums_01': os.path.join(DATA_DIR, '01 foros.csv'),          # NUEVO
    'forums_02': os.path.join(DATA_DIR, '02 foros.csv'),          # NUEVO
    '01 ams31may': os.path.join(DATA_DIR, '01 ams31may.csv'),
    'imi05': os.path.join(DATA_DIR, '02 imi05jun.csv'),
    'perfiles_moodle': os.path.join(DATA_DIR, 'perfilesmoodle.csv')
}

try:
    conn = sqlite3.connect(DB_PATH)
    for table_name, file_path in csv_files.items():
        if os.path.exists(file_path):
            print(f"Procesando {os.path.basename(file_path)} -> tabla '{table_name}'...")
            df = pd.read_csv(file_path, sep=',')
            df.to_sql(table_name, conn, if_exists='replace', index=False)
            print(f"Tabla '{table_name}' creada exitosamente.")
        else:
            print(f"ADVERTENCIA: El archivo no se encontró: {file_path}")
    print("\n¡Configuración de la base de datos completada!")
except Exception as e:
    print(f"\nOcurrió un error: {e}")
finally:
    if 'conn' in locals() and conn:
        conn.close()