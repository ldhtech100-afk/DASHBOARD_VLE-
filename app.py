from flask import Flask, render_template, request, redirect, url_for, jsonify
from models import db, SDM, CMO, VLE, DailyRecord
from datetime import date, datetime, timedelta
from sqlalchemy import func, desc
import os

app = Flask(__name__)
# Ensure instance path exists
try:
    os.makedirs(app.instance_path)
except OSError:
    pass

db_path = os.path.join(app.instance_path, 'cmo_system.db')
# Use DATABASE_URL from environment if available (for production deployment)
# Fallback to SQLite for local development
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{db_path}')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# --- Helpers ---

def get_date_range(period='today', ref_date=None):
    if ref_date is None:
        ref_date = date.today()
    
    if period == 'today':
        return ref_date, ref_date
    elif period == 'week':
        start = ref_date - timedelta(days=ref_date.weekday())
        end = start + timedelta(days=6)
        return start, end
    elif period == 'month':
        start = ref_date.replace(day=1)
        import calendar
        _, last_day = calendar.monthrange(ref_date.year, ref_date.month)
        end = ref_date.replace(day=last_day)
        return start, end
    return ref_date, ref_date

def get_vle_stats(vles_query, start_date, end_date):
    """
    Returns aggregated stats for VLEs in the given query within date range.
    """
    stats = db.session.query(
        VLE.vle_number,
        func.sum(DailyRecord.cards_issued).label('total')
    ).join(DailyRecord).filter(
        DailyRecord.vle_id.in_([v.id for v in vles_query]),
        DailyRecord.date >= start_date,
        DailyRecord.date <= end_date
    ).group_by(VLE.vle_number).all()
    
    return stats

def get_top_bottom_vles(vle_ids, start_date, end_date, limit=3):
    query = db.session.query(
        VLE.vle_number,
        func.sum(DailyRecord.cards_issued).label('total')
    ).join(DailyRecord).filter(
        DailyRecord.vle_id.in_(vle_ids),
        DailyRecord.date >= start_date,
        DailyRecord.date <= end_date
    ).group_by(VLE.vle_number)
    
    top = query.order_by(desc('total')).limit(limit).all()
    bottom = query.order_by('total').limit(limit).all()
    return top, bottom

def get_missing_vles(all_vles, date_check):
    """
    Returns list of VLE objects that have NO record for date_check.
    """
    # Active VLE IDs on that date
    active_ids = db.session.query(DailyRecord.vle_id).filter(DailyRecord.date == date_check).distinct()
    active_ids_list = [r[0] for r in active_ids]
    
    missing = [v for v in all_vles if v.id not in active_ids_list]
    return missing

# --- Routes ---

@app.route('/')
def landing():
    sdms = SDM.query.all()
    return render_template('landing.html', sdms=sdms)

@app.route('/dc')
def dc_dashboard():
    today = date.today()
    
    # 1. Total Cards
    # Today
    total_today = db.session.query(func.sum(DailyRecord.cards_issued)).filter(DailyRecord.date == today).scalar() or 0
    
    # Week
    w_start, w_end = get_date_range('week', today)
    total_week = db.session.query(func.sum(DailyRecord.cards_issued)).filter(
        DailyRecord.date >= w_start, DailyRecord.date <= w_end
    ).scalar() or 0
    
    # Month
    m_start, m_end = get_date_range('month', today)
    total_month = db.session.query(func.sum(DailyRecord.cards_issued)).filter(
        DailyRecord.date >= m_start, DailyRecord.date <= m_end
    ).scalar() or 0
    
    # 2. SDM Performance (All Time or Month? User asked "which sdm has issue most"). Let's do All Time for simplicity or Month. 
    # Let's do All Time + Today breakdown for graph.
    sdm_stats = db.session.query(
        SDM.name,
        func.sum(DailyRecord.cards_issued).label('total')
    ).join(CMO).join(VLE).join(DailyRecord).group_by(SDM.name).order_by(desc('total')).all()
    
    best_sdm = sdm_stats[0] if sdm_stats else ("N/A", 0)
    worst_sdm = sdm_stats[-1] if sdm_stats else ("N/A", 0)
    
    # Graph Data (SDM vs Total Issued)
    graph_labels = [s[0] for s in sdm_stats]
    graph_data = [s[1] for s in sdm_stats]
    
    # 3. Top/Bottom 3 VLEs (District Wide) - Specific Date (Today), Week, All Time
    all_vle_ids = [v.id for v in VLE.query.all()]
    
    # Specific Date (Today)
    top_today, _ = get_top_bottom_vles(all_vle_ids, today, today)
    
    # Specific Week
    top_week, bottom_week = get_top_bottom_vles(all_vle_ids, w_start, w_end)
    
    # All Time (Highest/Least number of card issue)
    # Approx logic: Sum of all cards per VLE
    top_all, bottom_all = get_top_bottom_vles(all_vle_ids, date.min, date.max)

    # 4. Missing Reports Drill-down (SDM Level)
    # List SDMs with count of their missing VLEs
    sdm_missing_stats = []
    all_sdms = SDM.query.all()
    for sdm in all_sdms:
        # Get all VLEs for this SDM
        vles = db.session.query(VLE).join(CMO).filter(CMO.sdm_id == sdm.id).all()
        # Calculate missing count
        missing_list = get_missing_vles(vles, today)
        sdm_missing_stats.append({
            'id': sdm.id,
            'name': sdm.name,
            'missing_count': len(missing_list)
        })

    return render_template('dc_dashboard.html',
                           total_today=total_today,
                           total_week=total_week,
                           total_month=total_month,
                           best_sdm=best_sdm,
                           worst_sdm=worst_sdm,
                           sdm_missing_stats=sdm_missing_stats,
                           graph_labels=graph_labels,
                           graph_data=graph_data,
                           top_today=top_today,
                           top_week=top_week,
                           bottom_week=bottom_week,
                           top_all=top_all,
                           bottom_all=bottom_all)

@app.route('/sdm/<int:sdm_id>')
def sdm_dashboard(sdm_id):
    sdm = SDM.query.get_or_404(sdm_id)
    today = date.today()
    
    # Get all VLEs for this SDM
    vles = db.session.query(VLE).join(CMO).filter(CMO.sdm_id == sdm_id).all()
    vle_ids = [v.id for v in vles]
    
    # 1. Non-compliant VLEs (Today) - Grouped by CMO (SMO)
    cmos = CMO.query.filter_by(sdm_id=sdm_id).all()
    cmo_missing_stats = []
    total_missing_count = 0
    
    for cmo in cmos:
        cmo_vles = cmo.vles
        missing = get_missing_vles(cmo_vles, today)
        count = len(missing)
        total_missing_count += count
        cmo_missing_stats.append({
            'id': cmo.id,
            'name': cmo.name,
            'missing_count': count
        })
    
    # 2. Top/Bottom 3 VLEs
    top_today, _ = get_top_bottom_vles(vle_ids, today, today)
    w_start, w_end = get_date_range('week', today)
    top_week, bottom_week = get_top_bottom_vles(vle_ids, w_start, w_end)
    top_all, bottom_all = get_top_bottom_vles(vle_ids, date.min, date.max)
    
    return render_template('sdm_dashboard.html',
                           sdm=sdm,
                           total_missing_count=total_missing_count,
                           cmo_missing_stats=cmo_missing_stats,
                           top_today=top_today,
                           top_week=top_week,
                           bottom_week=bottom_week,
                           top_all=top_all,
                           bottom_all=bottom_all)

@app.route('/cmo/<int:cmo_id>')
def cmo_dashboard(cmo_id):
    cmo = CMO.query.get_or_404(cmo_id)
    today = date.today()
    
    vles = cmo.vles
    vle_ids = [v.id for v in vles]
    
    # 1. Non-compliant
    missing_vles = get_missing_vles(vles, today)
    
    # 2. VLE List with counts (Today)
    vle_performance = []
    for vle in vles:
        # Optimization: Could be a single query, but loop is fine for small N (~10)
        rec = DailyRecord.query.filter_by(vle_id=vle.id, date=today).first()
        count = rec.cards_issued if rec else 0
        vle_performance.append({'name': vle.vle_number, 'count': count})
        
    # 3. Top/Bottom 3
    top_today, _ = get_top_bottom_vles(vle_ids, today, today)
    w_start, w_end = get_date_range('week', today)
    top_week, bottom_week = get_top_bottom_vles(vle_ids, w_start, w_end)
    top_all, bottom_all = get_top_bottom_vles(vle_ids, date.min, date.max)
    
    return render_template('cmo_dashboard.html',
                           cmo=cmo,
                           missing_vles=missing_vles,
                           vle_performance=vle_performance,
                           top_today=top_today,
                           top_week=top_week,
                           bottom_week=bottom_week,
                           top_all=top_all,
                           bottom_all=bottom_all)

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    message = None
    if request.method == 'POST':
        cmo_id = request.form.get('cmo_id')
        vle_number = request.form.get('vle_number')
        date_str = request.form.get('date')
        cards_issued = request.form.get('cards_issued')
        
        try:
            record_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            cards_issued_int = int(cards_issued)
            
            # Check/Create VLE
            vle = VLE.query.filter_by(vle_number=vle_number).first()
            if not vle:
                vle = VLE(vle_number=vle_number, cmo_id=cmo_id)
                db.session.add(vle)
                db.session.commit()
            else:
                if str(vle.cmo_id) != str(cmo_id):
                    vle.cmo_id = cmo_id
                    db.session.commit()
            
            # Record
            existing_record = DailyRecord.query.filter_by(vle_id=vle.id, date=record_date).first()
            if existing_record:
                existing_record.cards_issued = cards_issued_int
            else:
                record = DailyRecord(vle_id=vle.id, cards_issued=cards_issued_int, date=record_date)
                db.session.add(record)
            
            db.session.commit()
            message = "Record submitted successfully!"
        except Exception as e:
            message = f"Error: {str(e)}"

    sdms = SDM.query.all()
    return render_template('form.html', sdms=sdms, today=date.today(), message=message)

@app.route('/api/cmos/<int:sdm_id>')
def get_cmos(sdm_id):
    cmos = CMO.query.filter_by(sdm_id=sdm_id).all()
    return jsonify([{'id': c.id, 'name': c.name} for c in cmos])

if __name__ == '__main__':
    app.run()
