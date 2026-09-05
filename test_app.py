import unittest
import json
from app import app
from database import get_db_connection, get_metadata, get_college_detail
from predictor import predict_colleges

class EamcetPredictorTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_database_connection(self):
        """Test database connection and tables."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM colleges")
        col_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM cutoffs")
        cutoff_count = cursor.fetchone()[0]
        conn.close()

        self.assertGreater(col_count, 0, "Colleges table should not be empty")
        self.assertGreater(cutoff_count, 0, "Cutoffs table should not be empty")

    def test_metadata(self):
        """Test metadata dictionary."""
        meta = get_metadata()
        self.assertIn("categories", meta)
        self.assertIn("branches", meta)
        self.assertIn("districts", meta)
        self.assertIn("college_types", meta)
        self.assertIn("OC", meta["categories"])

    def test_predictor_logic_rank_25000(self):
        """Test rank prediction logic for rank 25,000."""
        res = predict_colleges(student_rank=25000, category='OC', gender='BOYS')
        self.assertEqual(res['student_rank'], 25000)
        self.assertGreater(len(res['colleges']), 0)
        
        # Check summary categorization keys
        self.assertIn('high_chance_count', res['summary'])
        self.assertIn('possible_count', res['summary'])
        self.assertIn('low_chance_count', res['summary'])

        # Check sample branch item has badge_color, chance_category, ml_probability
        sample_col = res['colleges'][0]
        sample_branch = sample_col['branches'][0]
        self.assertIn(sample_branch['chance_category'], ['High Chance', 'Possible', 'Low Chance'])
        self.assertIn(sample_branch['badge_color'], ['success', 'warning', 'danger'])

    def test_web_routes(self):
        """Test page routes HTTP status codes."""
        routes = ['/', '/predict?rank=25000&category=OC&gender=BOYS', '/college/CBIT', '/compare', '/cutoffs', '/about', '/contact']
        for route in routes:
            response = self.app.get(route)
            self.assertEqual(response.status_code, 200, f"Route {route} failed with status {response.status_code}")

    def test_api_predict_endpoint(self):
        """Test /api/predict POST endpoint."""
        payload = {
            "rank": 15000,
            "category": "OC",
            "gender": "BOYS",
            "branch": "CSE"
        }
        response = self.app.post('/api/predict', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['student_rank'], 15000)
        self.assertGreater(len(data['colleges']), 0)

    def test_api_cutoffs_endpoint(self):
        """Test /api/cutoffs GET endpoint."""
        response = self.app.get('/api/cutoffs?page=1&per_page=10&category=OC')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['page'], 1)
        self.assertEqual(len(data['data']), 10)

    def test_api_compare_endpoint(self):
        """Test /api/compare POST endpoint."""
        payload = {
            "college_codes": ["CBIT", "VNRV"],
            "category": "OC",
            "gender": "BOYS"
        }
        response = self.app.post('/api/compare', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data['colleges']), 2)

if __name__ == '__main__':
    unittest.main()
