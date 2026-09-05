import os
from flask import Flask, render_template, request, jsonify, redirect, url_for
from database import init_db, get_metadata, get_all_colleges, get_college_detail, get_db_connection
from predictor import predict_colleges, train_ml_model

app = Flask(__name__)

# Ensure Database is initialized on startup
init_db()
train_ml_model()

# ================= PAGE ROUTES =================

@app.route('/')
def index():
    metadata = get_metadata()
    return render_template('index.html', metadata=metadata)

@app.route('/predict', methods=['GET', 'POST'])
def predict_page():
    metadata = get_metadata()
    
    # Get parameters from query string (GET) or form data (POST)
    if request.method == 'POST':
        student_rank = request.form.get('rank', type=int, default=25000)
        category = request.form.get('category', default='OC')
        gender = request.form.get('gender', default='BOYS')
        branch = request.form.get('branch', default='ALL')
        district = request.form.get('district', default='ALL')
        college_type = request.form.get('college_type', default='ALL')
    else:
        student_rank = request.args.get('rank', type=int, default=25000)
        category = request.args.get('category', default='OC')
        gender = request.args.get('gender', default='BOYS')
        branch = request.args.get('branch', default='ALL')
        district = request.args.get('district', default='ALL')
        college_type = request.args.get('college_type', default='ALL')

    results = predict_colleges(
        student_rank=student_rank,
        category=category,
        gender=gender,
        preferred_branch=branch,
        college_type=college_type,
        district=district
    )

    return render_template('results.html', results=results, metadata=metadata, query_params={
        "rank": student_rank,
        "category": category,
        "gender": gender,
        "branch": branch,
        "district": district,
        "college_type": college_type
    })

@app.route('/college/<college_code>')
def college_detail_page(college_code):
    college = get_college_detail(college_code)
    if not college:
        return render_template('404.html', message="College not found"), 404
    metadata = get_metadata()
    return render_template('college_detail.html', college=college, metadata=metadata)

@app.route('/compare')
def compare_page():
    metadata = get_metadata()
    colleges = get_all_colleges()
    return render_template('compare.html', metadata=metadata, colleges=colleges)

@app.route('/cutoffs')
def cutoffs_page():
    metadata = get_metadata()
    return render_template('cutoffs.html', metadata=metadata)

@app.route('/about')
def about_page():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact_page():
    message_sent = False
    if request.method == 'POST':
        message_sent = True
    return render_template('contact.html', message_sent=message_sent)


# ================= REST API ENDPOINTS =================

@app.route('/api/predict', methods=['POST'])
def api_predict():
    data = request.get_json() or request.form
    student_rank = int(data.get('rank', 25000))
    category = data.get('category', 'OC')
    gender = data.get('gender', 'BOYS')
    branch = data.get('branch', 'ALL')
    district = data.get('district', 'ALL')
    college_type = data.get('college_type', 'ALL')

    results = predict_colleges(
        student_rank=student_rank,
        category=category,
        gender=gender,
        preferred_branch=branch,
        college_type=college_type,
        district=district
    )
    return jsonify(results)

@app.route('/api/metadata')
def api_metadata():
    return jsonify(get_metadata())

@app.route('/api/colleges')
def api_colleges():
    return jsonify(get_all_colleges())

@app.route('/api/colleges/<college_code>')
def api_college_detail(college_code):
    college = get_college_detail(college_code)
    if not college:
        return jsonify({"error": "College not found"}), 404
    return jsonify(college)

@app.route('/api/cutoffs')
def api_cutoffs():
    search = request.args.get('search', '').strip()
    category = request.args.get('category', 'ALL')
    gender = request.args.get('gender', 'ALL')
    branch = request.args.get('branch', 'ALL')
    year = request.args.get('year', 'ALL')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)

    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT c.id, col.code as college_code, col.name as college_name, col.location, col.district, col.college_type,
               b.code as branch_code, b.name as branch_name, c.category, c.gender, c.round, c.year,
               c.opening_rank, c.closing_rank
        FROM cutoffs c
        JOIN colleges col ON c.college_id = col.id
        JOIN branches b ON c.branch_id = b.id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (col.name LIKE ? OR col.code LIKE ? OR b.name LIKE ? OR col.location LIKE ?)"
        s = f"%{search}%"
        params.extend([s, s, s, s])

    if category != 'ALL':
        query += " AND c.category = ?"
        params.append(category)

    if gender != 'ALL':
        query += " AND c.gender = ?"
        params.append(gender)

    if branch != 'ALL':
        query += " AND b.code = ?"
        params.append(branch)

    if year != 'ALL':
        query += " AND c.year = ?"
        params.append(int(year))

    # Count total
    count_query = f"SELECT COUNT(*) FROM ({query})"
    cursor.execute(count_query, params)
    total_count = cursor.fetchone()[0]

    # Pagination
    query += " ORDER BY col.name, b.code, c.year DESC LIMIT ? OFFSET ?"
    offset = (page - 1) * per_page
    params.extend([per_page, offset])

    cursor.execute(query, params)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total_count": total_count,
        "total_pages": (total_count + per_page - 1) // per_page,
        "data": rows
    })

@app.route('/api/compare', methods=['POST'])
def api_compare():
    data = request.get_json() or {}
    college_codes = data.get('college_codes', [])
    category = data.get('category', 'OC')
    gender = data.get('gender', 'BOYS')
    student_rank = data.get('rank', 25000)

    comparison_results = []
    for code in college_codes:
        col = get_college_detail(code)
        if col:
            # Filter cutoffs for the specified category & gender
            rel_cutoffs = [
                c for c in col.get('cutoffs', [])
                if (c['category'] == category or category == 'ALL') and (c['gender'] == gender or gender == 'ALL') and c['year'] == 2024
            ]
            col['filtered_cutoffs'] = rel_cutoffs
            comparison_results.append(col)

    return jsonify({
        "student_rank": student_rank,
        "category": category,
        "gender": gender,
        "colleges": comparison_results
    })

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html', message="Page not found"), 404

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting EAMCET Predictor Web App on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)
