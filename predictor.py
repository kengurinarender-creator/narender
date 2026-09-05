import os
import sqlite3
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from database import get_db_connection

class PredictorEngine:
    def __init__(self):
        pass

_ml_model = None
_label_encoders = {}

def train_ml_model():
    """Train a machine learning classifier on historical cutoff dataset to estimate admission probability."""
    global _ml_model, _label_encoders
    conn = get_db_connection()
    df = pd.read_sql_query("""
        SELECT c.closing_rank, c.opening_rank, c.category, c.gender, col.college_type, b.code as branch_code
        FROM cutoffs c
        JOIN colleges col ON c.college_id = col.id
        JOIN branches b ON c.branch_id = b.id
        WHERE c.year = 2024
    """, conn)
    conn.close()

    if df.empty:
        return

    # Generate synthetic historical student query data for ML model training
    np.random.seed(42)
    training_data = []

    for _, row in df.iterrows():
        closing = row['closing_rank']
        # Sample student ranks around closing rank
        for factor in [0.4, 0.6, 0.75, 0.85, 0.95, 1.0, 1.05, 1.15, 1.3, 1.6]:
            simulated_rank = int(closing * factor)
            # Label: 1 if admitted (rank <= closing * 1.05 with high chance), 0 otherwise
            ratio = simulated_rank / max(1, closing)
            admitted = 1 if ratio <= 1.0 else (1 if np.random.rand() < max(0.0, 1.0 - (ratio - 1.0) * 3) else 0)
            
            training_data.append({
                'ratio': ratio,
                'closing_rank': closing,
                'category': row['category'],
                'gender': row['gender'],
                'college_type': row['college_type'],
                'branch_code': row['branch_code'],
                'admitted': admitted
            })

    train_df = pd.DataFrame(training_data)
    X = train_df[['ratio', 'closing_rank']].values
    y = train_df['admitted'].values

    rf = RandomForestClassifier(n_estimators=50, max_depth=8, random_state=42)
    rf.fit(X, y)
    _ml_model = rf
    print("Machine Learning admission prediction model trained successfully!")

def predict_colleges(student_rank, category='OC', gender='BOYS', preferred_branch='ALL',
                     college_type='ALL', district='ALL', max_results=200):
    """
    Main prediction logic:
    Queries database cutoffs and calculates chance categories and admission probabilities.
    """
    global _ml_model
    if _ml_model is None:
        train_ml_model()

    conn = get_db_connection()
    cursor = conn.cursor()

    # Base query for latest available cutoffs (2024 Phase 1 / Final Phase)
    query = """
        SELECT 
            col.id as college_id,
            col.code as college_code,
            col.name as college_name,
            col.location,
            col.district,
            col.college_type,
            col.rating as college_rating,
            b.code as branch_code,
            b.name as branch_name,
            c.category,
            c.gender,
            c.year,
            c.round,
            c.opening_rank,
            c.closing_rank
        FROM cutoffs c
        JOIN colleges col ON c.college_id = col.id
        JOIN branches b ON c.branch_id = b.id
        WHERE c.year = (SELECT MAX(year) FROM cutoffs)
          AND (c.category = ? OR ? = 'ALL')
          AND (c.gender = ? OR c.gender = 'BOYS' OR ? = 'ALL')
    """
    params = [category, category, gender, gender]

    if preferred_branch and preferred_branch != 'ALL':
        query += " AND (b.code = ? OR b.name LIKE ?)"
        params.extend([preferred_branch, f"%{preferred_branch}%"])

    if college_type and college_type != 'ALL':
        query += " AND col.college_type = ?"
        params.append(college_type)

    if district and district != 'ALL':
        query += " AND col.district = ?"
        params.append(district)

    query += " ORDER BY c.closing_rank ASC"

    cursor.execute(query, params)
    raw_results = [dict(r) for r in cursor.fetchall()]
    conn.close()

    # Process and categorize predictions
    college_grouped = {}
    high_count = 0
    possible_count = 0
    low_count = 0

    for item in raw_results:
        closing = item['closing_rank']
        delta = closing - student_rank
        ratio = student_rank / max(1, closing)

        # Categorization logic
        if student_rank <= int(closing * 0.85) or delta >= 3000:
            chance_category = "High Chance"
            badge_color = "success" # Green
            chance_score = 90 + min(9, int((1.0 - ratio) * 15))
            high_count += 1
        elif student_rank <= int(closing * 1.10) or delta >= -1500:
            chance_category = "Possible"
            badge_color = "warning" # Yellow
            chance_score = 50 + int((1.0 - ratio) * 40)
            possible_count += 1
        else:
            chance_category = "Low Chance"
            badge_color = "danger" # Red
            chance_score = max(5, int(40 - (ratio - 1.1) * 30))
            low_count += 1

        chance_score = max(5, min(98, chance_score))

        # ML model probability refinement
        ml_prob = None
        if _ml_model is not None:
            features = np.array([[ratio, closing]])
            prob = _ml_model.predict_proba(features)[0][1]
            ml_prob = round(float(prob) * 100, 1)

        branch_pred = {
            "branch_code": item['branch_code'],
            "branch_name": item['branch_name'],
            "opening_rank": item['opening_rank'],
            "closing_rank": item['closing_rank'],
            "delta": delta,
            "ratio": round(ratio, 2),
            "chance_category": chance_category,
            "badge_color": badge_color,
            "chance_score": chance_score,
            "ml_probability": ml_prob,
            "category": item['category'],
            "gender": item['gender'],
            "year": item['year']
        }

        col_code = item['college_code']
        if col_code not in college_grouped:
            college_grouped[col_code] = {
                "college_id": item['college_id'],
                "college_code": col_code,
                "college_name": item['college_name'],
                "location": item['location'],
                "district": item['district'],
                "college_type": item['college_type'],
                "college_rating": item['college_rating'],
                "branches": [],
                "best_chance": "Low Chance",
                "min_closing_rank": closing,
                "max_closing_rank": closing
            }

        college_grouped[col_code]["branches"].append(branch_pred)
        
        # Update college best chance badge
        curr_best = college_grouped[col_code]["best_chance"]
        if chance_category == "High Chance":
            college_grouped[col_code]["best_chance"] = "High Chance"
        elif chance_category == "Possible" and curr_best != "High Chance":
            college_grouped[col_code]["best_chance"] = "Possible"

        college_grouped[col_code]["min_closing_rank"] = min(college_grouped[col_code]["min_closing_rank"], closing)
        college_grouped[col_code]["max_closing_rank"] = max(college_grouped[col_code]["max_closing_rank"], closing)

    college_list = list(college_grouped.values())

    # Sort colleges by best chance and then min closing rank
    chance_weight = {"High Chance": 3, "Possible": 2, "Low Chance": 1}
    college_list.sort(key=lambda c: (-chance_weight[c["best_chance"]], c["min_closing_rank"]))

    return {
        "student_rank": student_rank,
        "category": category,
        "gender": gender,
        "preferred_branch": preferred_branch,
        "college_type": college_type,
        "district": district,
        "summary": {
            "total_colleges": len(college_list),
            "total_options": len(raw_results),
            "high_chance_count": high_count,
            "possible_count": possible_count,
            "low_chance_count": low_count
        },
        "colleges": college_list[:max_results]
    }

if __name__ == "__main__":
    train_ml_model()
    res = predict_colleges(student_rank=25000, category='OC', gender='BOYS')
    print(f"Prediction result for rank 25,000: Found {res['summary']['total_colleges']} colleges")
    print("Sample college:", res['colleges'][0]['college_name'], "Best chance:", res['colleges'][0]['best_chance'])
