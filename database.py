import os
import sqlite3
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(__file__), "eamcet_predictor.db")
CSV_PATH = os.path.join(os.path.dirname(__file__), "eamcet_data.csv")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create database schema and seed data from eamcet_data.csv if needed."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create colleges table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS colleges (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        district TEXT NOT NULL,
        college_type TEXT NOT NULL,
        rating REAL DEFAULT 4.0
    );
    """)

    # Create branches table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS branches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL
    );
    """)

    # Create cutoffs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cutoffs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        college_id INTEGER NOT NULL,
        branch_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        gender TEXT NOT NULL,
        round TEXT NOT NULL,
        year INTEGER NOT NULL,
        opening_rank INTEGER NOT NULL,
        closing_rank INTEGER NOT NULL,
        FOREIGN KEY (college_id) REFERENCES colleges (id),
        FOREIGN KEY (branch_id) REFERENCES branches (id)
    );
    """)
    conn.commit()

    # Seed data from CSV if cutoffs table is empty
    cursor.execute("SELECT COUNT(*) FROM cutoffs;")
    count = cursor.fetchone()[0]

    if count == 0 and os.path.exists(CSV_PATH):
        print("Seeding database from eamcet_data.csv...")
        df = pd.read_csv(CSV_PATH)

        # Insert Colleges
        unique_colleges = df[['College_Code', 'College_Name', 'Location', 'District', 'College_Type', 'College_Rating']].drop_duplicates()
        for _, row in unique_colleges.iterrows():
            cursor.execute("""
                INSERT OR IGNORE INTO colleges (code, name, location, district, college_type, rating)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (row['College_Code'], row['College_Name'], row['Location'], row['District'], row['College_Type'], float(row['College_Rating'])))

        # Insert Branches
        unique_branches = df[['Branch_Code', 'Branch_Name']].drop_duplicates()
        for _, row in unique_branches.iterrows():
            cursor.execute("""
                INSERT OR IGNORE INTO branches (code, name)
                VALUES (?, ?)
            """, (row['Branch_Code'], row['Branch_Name']))

        conn.commit()

        # Build lookup dicts
        cursor.execute("SELECT code, id FROM colleges")
        col_map = dict(cursor.fetchall())

        cursor.execute("SELECT code, id FROM branches")
        br_map = dict(cursor.fetchall())

        # Insert Cutoffs in batches
        cutoff_records = []
        for _, row in df.iterrows():
            c_id = col_map.get(row['College_Code'])
            b_id = br_map.get(row['Branch_Code'])
            if c_id and b_id:
                cutoff_records.append((
                    c_id, b_id,
                    str(row['Category']),
                    str(row['Gender']),
                    str(row['Counselling_Round']),
                    int(row['Year']),
                    int(row['Opening_Rank']),
                    int(row['Closing_Rank'])
                ))

        cursor.executemany("""
            INSERT INTO cutoffs (college_id, branch_id, category, gender, round, year, opening_rank, closing_rank)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, cutoff_records)

        conn.commit()
        print(f"Successfully seeded {len(cutoff_records)} cutoffs into SQLite database!")

    conn.close()

def get_metadata():
    """Get filter values for frontend dropdowns."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT DISTINCT category FROM cutoffs ORDER BY category")
    categories = [r[0] for r in cursor.fetchall()]

    cursor.execute("SELECT DISTINCT gender FROM cutoffs ORDER BY gender")
    genders = [r[0] for r in cursor.fetchall()]

    cursor.execute("SELECT code, name FROM branches ORDER BY name")
    branches = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT DISTINCT district FROM colleges ORDER BY district")
    districts = [r[0] for r in cursor.fetchall()]

    cursor.execute("SELECT DISTINCT college_type FROM colleges ORDER BY college_type")
    college_types = [r[0] for r in cursor.fetchall()]

    cursor.execute("SELECT DISTINCT year FROM cutoffs ORDER BY year DESC")
    years = [r[0] for r in cursor.fetchall()]

    conn.close()

    return {
        "categories": categories,
        "genders": genders,
        "branches": branches,
        "districts": districts,
        "college_types": college_types,
        "years": years
    }

def get_all_colleges():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM colleges ORDER BY name")
    cols = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return cols

def get_college_detail(college_code_or_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if str(college_code_or_id).isdigit():
        cursor.execute("SELECT * FROM colleges WHERE id = ?", (college_code_or_id,))
    else:
        cursor.execute("SELECT * FROM colleges WHERE code = ?", (college_code_or_id,))
        
    col = cursor.fetchone()
    if not col:
        conn.close()
        return None

    college_dict = dict(col)

    # Fetch branch cutoffs for latest year (2024 Phase 1 / Final Phase)
    cursor.execute("""
        SELECT b.code as branch_code, b.name as branch_name, c.category, c.gender,
               c.year, c.round, c.opening_rank, c.closing_rank
        FROM cutoffs c
        JOIN branches b ON c.branch_id = b.id
        WHERE c.college_id = ?
        ORDER BY b.name, c.category, c.gender, c.year DESC
    """, (college_dict['id'],))
    
    cutoffs = [dict(r) for r in cursor.fetchall()]
    conn.close()

    college_dict['cutoffs'] = cutoffs
    return college_dict

if __name__ == "__main__":
    init_db()
    print("Metadata:", get_metadata())
