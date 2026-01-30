import unittest
from app import app, db, SDM, CMO, VLE, DailyRecord
from datetime import date

class CMOAppTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        db.create_all()
        
        # Seed
        sdm = SDM(name='Test SDM')
        db.session.add(sdm)
        db.session.commit()
        
        cmo = CMO(name='Test CMO', sdm_id=sdm.id)
        db.session.add(cmo)
        db.session.commit()
        
        self.cmo_id = cmo.id

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_dashboard(self):
        rv = self.app.get('/')
        assert rv.status_code == 200
        assert b'District Card Issuance System' in rv.data

    def test_submit_record(self):
        # Initial count
        assert DailyRecord.query.count() == 0
        
        # Submit
        rv = self.app.post('/submit', data=dict(
            cmo_id=self.cmo_id,
            vle_number='TESTVLE001',
            date=str(date.today()),
            cards_issued=100
        ), follow_redirects=True)
        
        assert rv.status_code == 200
        assert b'Record submitted successfully' in rv.data
        
        # Check DB
        assert DailyRecord.query.count() == 1
        record = DailyRecord.query.first()
        assert record.cards_issued == 100
        assert record.vle.vle_number == 'TESTVLE001'

if __name__ == '__main__':
    unittest.main()
