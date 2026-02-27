import sqlite3
import os
from datetime import datetime

DB_PATH = 'neoguard.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Patients table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_uid TEXT UNIQUE NOT NULL,
        name TEXT,
        age_hours INTEGER,
        weight_grams INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Vital Logs (Time Series data)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS vital_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        hr REAL,
        o2sat REAL,
        temp REAL,
        sbp REAL,
        map REAL,
        dbp REAL,
        resp REAL,
        wbc REAL,
        lactate REAL,
        prediction_score REAL,
        prediction_label TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients (id)
    )
    ''')
    
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
