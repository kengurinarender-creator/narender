import csv
import random

# Seed for reproducible realistic data
random.seed(42)

colleges = [
    {"code": "JNTUH", "name": "JNTU College of Engineering, Hyderabad", "location": "Kukatpally, Hyderabad", "district": "Hyderabad", "type": "Government", "rating": 4.8},
    {"code": "OUCE", "name": "OU College of Engineering, Hyderabad", "location": "Osmania University, Hyderabad", "district": "Hyderabad", "type": "Government", "rating": 4.7},
    {"code": "CBIT", "name": "Chaitanya Bharathi Institute of Technology", "location": "Gandipet, Hyderabad", "district": "Rangareddy", "type": "Private Autonomous", "rating": 4.6},
    {"code": "VNRV", "name": "VNR Vignana Jyothi Institute of Engg & Tech", "location": "Bachupally, Hyderabad", "district": "Medchal-Malkajgiri", "type": "Private Autonomous", "rating": 4.6},
    {"code": "VCEH", "name": "Vasavi College of Engineering", "location": "Ibrahimbagh, Hyderabad", "district": "Hyderabad", "type": "Private Autonomous", "rating": 4.5},
    {"code": "CVRH", "name": "CVR College of Engineering", "location": "Ibrahimpatnam, Hyderabad", "district": "Rangareddy", "type": "Private Autonomous", "rating": 4.4},
    {"code": "GRIET", "name": "Gokaraju Rangaraju Institute of Engg & Tech", "location": "Bachupally, Hyderabad", "district": "Medchal-Malkajgiri", "type": "Private Autonomous", "rating": 4.4},
    {"code": "BVRI", "name": "BVRIT Hyderabad College of Engineering", "location": "Narsapur / Bachupally", "district": "Medak", "type": "Private Autonomous", "rating": 4.3},
    {"code": "SNIST", "name": "Sreenidhi Institute of Science & Technology", "location": "Ghatkesar, Hyderabad", "district": "Medchal-Malkajgiri", "type": "Private Autonomous", "rating": 4.3},
    {"code": "MVSR", "name": "MVSR Engineering College", "location": "Nadergul, Hyderabad", "district": "Rangareddy", "type": "Private Autonomous", "rating": 4.2},
    {"code": "VARD", "name": "Vardhaman College of Engineering", "location": "Shamshabad, Hyderabad", "district": "Rangareddy", "type": "Private Autonomous", "rating": 4.2},
    {"code": "IARE", "name": "Institute of Aeronautical Engineering", "location": "Dundigal, Hyderabad", "district": "Medchal-Malkajgiri", "type": "Private Autonomous", "rating": 4.1},
    {"code": "ANUR", "name": "Anurag University", "location": "Venkatapur, Ghatkesar", "district": "Medchal-Malkajgiri", "type": "Private University", "rating": 4.1},
    {"code": "KITW", "name": "Kakatiya Institute of Technology & Science", "location": "Yerragattu, Warangal", "district": "Warangal", "type": "Private Autonomous", "rating": 4.2},
    {"code": "AUCE", "name": "Andhra University College of Engineering", "location": "Visakhapatnam", "district": "Visakhapatnam", "type": "Government", "rating": 4.7},
    {"code": "GVPV", "name": "Gayatri Vidya Parishad College of Engg", "location": "Madhurawada, Visakhapatnam", "district": "Visakhapatnam", "type": "Private Autonomous", "rating": 4.4},
    {"code": "RVRJ", "name": "RVR & JC College of Engineering", "location": "Chowdavaram, Guntur", "district": "Guntur", "type": "Private Autonomous", "rating": 4.3},
    {"code": "VRSE", "name": "VR Siddhartha Engineering College", "location": "Kanuru, Vijayawada", "district": "NTR Vijayawada", "type": "Private Autonomous", "rating": 4.4},
    {"code": "SVUC", "name": "SV University College of Engineering", "location": "Tirupati", "district": "Tirupati", "type": "Government", "rating": 4.6},
    {"code": "JNTUK", "name": "JNTU Kakinada University College of Engg", "location": "Kakinada", "district": "Kakinada", "type": "Government", "rating": 4.6},
    {"code": "SVECW", "name": "Shri Vishnu Engineering College for Women", "location": "Bhimavaram", "district": "West Godavari", "type": "Private Autonomous", "rating": 4.3},
    {"code": "SRKR", "name": "SRKR Engineering College", "location": "Bhimavaram", "district": "West Godavari", "type": "Private Autonomous", "rating": 4.2},
    {"code": "GPREC", "name": "G. Pulla Reddy Engineering College", "location": "Kurnool", "district": "Kurnool", "type": "Private Autonomous", "rating": 4.2},
    {"code": "VVIT", "name": "Vasireddy Venkatadri Institute of Tech", "location": "Nambur, Guntur", "district": "Guntur", "type": "Private Autonomous", "rating": 4.1},
    {"code": "MJCET", "name": "Muffakham Jah College of Engg & Tech", "location": "Banjara Hills, Hyderabad", "district": "Hyderabad", "type": "Private Minority", "rating": 4.1}
]

branches = [
    {"code": "CSE", "name": "Computer Science & Engineering", "base_rank": 1000},
    {"code": "CSM", "name": "CSE (AI & Machine Learning)", "base_rank": 1400},
    {"code": "CSD", "name": "CSE (Data Science)", "base_rank": 1800},
    {"code": "INF", "name": "Information Technology", "base_rank": 2200},
    {"code": "ECE", "name": "Electronics & Communication Engg", "base_rank": 3500},
    {"code": "EEE", "name": "Electrical & Electronics Engg", "base_rank": 7000},
    {"code": "MEC", "name": "Mechanical Engineering", "base_rank": 10000},
    {"code": "CIV", "name": "Civil Engineering", "base_rank": 12000},
    {"code": "CHE", "name": "Chemical Engineering", "base_rank": 15000}
]

college_rank_multipliers = {
    "JNTUH": 1.0,
    "OUCE": 1.1,
    "AUCE": 1.15,
    "SVUC": 1.25,
    "JNTUK": 1.3,
    "CBIT": 1.8,
    "VNRV": 2.2,
    "VCEH": 2.5,
    "CVRH": 3.8,
    "GRIET": 4.2,
    "GVPV": 4.5,
    "VRSE": 4.8,
    "BVRI": 5.5,
    "SNIST": 5.8,
    "RVRJ": 6.2,
    "MVSR": 7.0,
    "VARD": 7.5,
    "KITW": 8.0,
    "IARE": 8.5,
    "SVECW": 8.8,
    "SRKR": 9.2,
    "GPREC": 9.8,
    "ANUR": 10.5,
    "VVIT": 11.2,
    "MJCET": 12.0
}

categories = [
    {"code": "OC", "mult": 1.0},
    {"code": "EWS", "mult": 1.15},
    {"code": "BC_A", "mult": 1.35},
    {"code": "BC_B", "mult": 1.25},
    {"code": "BC_C", "mult": 1.40},
    {"code": "BC_D", "mult": 1.30},
    {"code": "BC_E", "mult": 1.50},
    {"code": "SC", "mult": 3.50},
    {"code": "ST", "mult": 4.80}
]

genders = [
    {"code": "BOYS", "mult": 1.0},
    {"code": "GIRLS", "mult": 1.12}
]

years = [2024, 2023, 2022]
rounds = ["Phase 1", "Final Phase"]

rows = []
header = [
    "College_Code", "College_Name", "Location", "District", "College_Type", "College_Rating",
    "Branch_Code", "Branch_Name", "Category", "Gender", "Counselling_Round", "Year",
    "Opening_Rank", "Closing_Rank"
]

for col in colleges:
    c_code = col["code"]
    c_mult = college_rank_multipliers.get(c_code, 5.0)
    for b in branches:
        b_code = b["code"]
        b_base = b["base_rank"]
        for cat in categories:
            cat_code = cat["code"]
            cat_mult = cat["mult"]
            for g in genders:
                g_code = g["code"]
                g_mult = g["mult"]
                
                # Base closing rank calculation
                base_closing = int(b_base * c_mult * cat_mult * g_mult)
                
                # Slight variation across years & rounds
                for yr in years:
                    yr_factor = 1.0 if yr == 2024 else (0.95 if yr == 2023 else 0.90)
                    for r in rounds:
                        round_factor = 1.0 if r == "Phase 1" else 1.15
                        
                        # Calculate final realistic closing & opening rank
                        final_closing = int(base_closing * yr_factor * round_factor + random.randint(-150, 250))
                        final_closing = max(300, final_closing)
                        opening_margin = random.uniform(0.55, 0.85)
                        opening_rank = max(100, int(final_closing * opening_margin))
                        
                        rows.append([
                            c_code, col["name"], col["location"], col["district"], col["type"], col["rating"],
                            b_code, b["name"], cat_code, g_code, r, yr,
                            opening_rank, final_closing
                        ])

print(f"Total dataset rows generated: {len(rows)}")

with open("c:/Users/DELL/OneDrive/Documents/Eamcet_02/eamcet_data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(header)
    writer.writerows(rows)

print("eamcet_data.csv created successfully!")
