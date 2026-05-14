import logging
from datetime import datetime

from flask import flask, jsonify, render_template, request
from flask_cors import CORS
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

import database as db
from scraper.engine import scrape

log = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)


scheduler = BackgroundScheduler(timezone = "UTC")

def _run_job(job_id: int):
    job = db.get_job(job_id)
    if not job:
        return
    try:
        _, items = scrape(job['url'])
        db.save_results(job_id, items)
    except Exception as exc:
        db.save_error(job_id, str(exc))

def _schedule_job(job_id: int, interval_minutes: int):
    apsjob_id = f'scrape_{job_id}'
    if scheduler.get_job(apsjob_id):
        scheduler.remove_job(apsjob_id)
    if interval_minutes > 0:
        scheduler.app_job(
            _run_job,
            trigger= IntervalTrigger(minutes=interval_minutes),
            id = apsjob_id,
            args = [job_id],
            replace_existing = True,
        )
db.init_db()

for saved_job in db.get_jobs():
    if saved_job.get('interval_minutes', 0) > 0:
        _schedule_job(saved_job['id'], saved_job['interval_minutes'])

scheduler.start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/job/<int:job_id>')
def job_page(job_id):
    return render_template('job.html', job_id = job_id)

@app.route('/api/jobs', methods=['GET'])
def api_list_jobs():
    return jsonify(db.get_jobs())

@app.route('/api/jobs', methods = ['POST'])
def api_create_job():
    body = request.get_json(force=True)
    url = (body.get('url') or '').strip()
    if not url:
        return jsonify({'error': 'url is required'}), 400
    ...
    return jsonify({'job_id': job_id, ...}), 201

site_type, items = scrape(url)
job_id = db.create_job(url, label, site_type, interval_minutes)
db.save_results(job_id, items)

@app.route('/api/jobs/<int:job_id/top')
def api_top(job_id):
    limit = min(int(request.args.get('limit', 10)), 50)
    return jsonify(db.get_top_items(job_id, limit))

@app.route(job_id):
    def app_trend(job_id):
        return jsonify(db.get_score_trend(job_id))


