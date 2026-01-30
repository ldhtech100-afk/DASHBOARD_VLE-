from flask import Flask
from models import db, SDM, CMO, VLE, DailyRecord
import os
from datetime import date, timedelta
import random

def init_db():
    app = Flask(__name__)
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass
        
    db_path = os.path.join(app.instance_path, 'cmo_system.db')
    
    database_url = os.environ.get('DATABASE_URL')
    
    # If using local SQLite and not production DB, clean up file
    if not database_url and os.path.exists(db_path):
        os.remove(db_path)

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url or f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    
    # Data definition based on user request
    # Format: "SDM Name": [("SMO Name", "Sheet Link"), ...]
    hierarchy_data = {
        "SDM Jagraon": [
            ("Dr gurbinder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Aman Sharma", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Harwinder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ],
        "SDM West": [
            ("Dr Kawaljeet", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Bindu", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Ramninder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ],
        "SDM Raikot": [
            ("Dr. Mandeep", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Neelam", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Davinder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ],
        "SDM Payal": [
            ("Dr. Harbinder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Harwinder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ],
        "SDM East": [
            ("Dr. Rohit", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Harbinder", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Ramesh", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Rupinder Singh Gill", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Savita", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ],
        "SDM Samrala": [
            ("Dr. Jasdev", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Lakhwinder Singh", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ],
        "SDM Khanna": [
            ("Dr. M S Bhasin", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing"),
            ("Dr. Sudip Sidhu", "https://docs.google.com/spreadsheets/d/179_3BEpwPIt1kSFgQYb5SzdxkmNYVQpsyFNFN38_l-E/edit?usp=sharing")
        ]
    }

    with app.app_context():
        db.drop_all()
        db.create_all()
        
        print("Seeding Data...")
        
        cmos_list = []
        
        for sdm_name, smo_data in hierarchy_data.items():
            # Create SDM
            sdm = SDM(name=sdm_name)
            db.session.add(sdm)
            db.session.commit() # Commit to get ID
            
            # Create CMOs/SMOs for this SDM
            for smo_name, link in smo_data:
                cmo = CMO(name=smo_name, sheet_link=link, sdm_id=sdm.id)
                db.session.add(cmo)
                cmos_list.append(cmo)
            db.session.commit()

        # Create VLEs (e.g., 5 per CMO)
        vles_list = []
        for cmo in cmos_list:
            for i in range(1, 6):
                vle_num = f'VLE_{cmo.id}_{i}'
                # Generate random mobile number
                mobile = f"{random.randint(6000000000, 9999999999)}"
                vle = VLE(vle_number=vle_num, mobile_number=mobile, cmo_id=cmo.id)
                db.session.add(vle)
                vles_list.append(vle)
        db.session.commit()
        
        # Create Daily Records for last 30 days
        today = date.today()
        for day_offset in range(30):
            current_date = today - timedelta(days=day_offset)
            
            # Randomly select VLEs to report (80% compliance)
            reporting_vles = random.sample(vles_list, k=int(len(vles_list) * 0.8))
            
            for vle in reporting_vles:
                cards = random.randint(0, 50)
                record = DailyRecord(vle_id=vle.id, cards_issued=cards, date=current_date)
                db.session.add(record)
                
            if day_offset % 5 == 0:
                print(f"Generated records for {current_date}")
                db.session.commit() # Commit in batches
                
        db.session.commit()
        print("Seeding complete.")

if __name__ == '__main__':
    init_db()
