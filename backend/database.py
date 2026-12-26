import sqlite3

DB_PATH = "scholarsaathi.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Taaki data dictionary/JSON format mein mile
    return conn

# 1. Naya student save karne ke liye (One-Time Profile)
def add_student(full_name, category, annual_income, marks_percentage, domicile_state):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO students (full_name, category, annual_income, marks_percentage, domicile_state)
        VALUES (?, ?, ?, ?, ?)
    """, (full_name, category, annual_income, marks_percentage, domicile_state))
    student_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return student_id

# 2. Student ke documents save karne ke liye (Document Vault)
def add_document(student_id, doc_type, doc_number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO documents (student_id, doc_type, doc_number, is_verified)
        VALUES (?, ?, ?, 1)
    """, (student_id, doc_type, doc_number))
    conn.commit()
    conn.close()

# 3. Student ke hisab se eligible scholarships filter karne ke liye
def get_eligible_scholarships(category, annual_income, marks_percentage):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM scholarships
        WHERE (eligible_category = ? OR eligible_category = 'ALL')
          AND max_income >= ?
          AND min_marks <= ?
    """, (category, annual_income, marks_percentage))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]