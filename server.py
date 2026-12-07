import os
import json
import uuid
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
app.secret_key = os.urandom(24)

# --- Database Configuration ---
# Use PostgreSQL if DATABASE_URL is set, otherwise use in-memory database
database_url = os.environ.get('DATABASE_URL')

if database_url:
    import psycopg2
    app.config['DATABASE_URL'] = database_url
else:
    app.config['DATABASE_URL'] = None


# --- Project Model and Database ---
class ProjectDatabase:
    def __init__(self):
        self._init_db()

    def _get_conn(self):
        if app.config.get('DATABASE_URL'):
            return psycopg2.connect(app.config['DATABASE_URL'], sslmode='require')
        else:
            return None

    def _init_db(self):
        conn = self._get_conn()
        if conn:
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS projects (
                            id VARCHAR(255) PRIMARY KEY,
                            title VARCHAR(255) NOT NULL,
                            category VARCHAR(100),
                            duration_hours INTEGER NOT NULL,
                            team_size INTEGER NOT NULL,
                            hourly_rate INTEGER NOT NULL,
                            infrastructure_cost INTEGER DEFAULT 0,
                            cloud_services_cost INTEGER DEFAULT 0,
                            profit_margin DECIMAL(5,2) DEFAULT 0.2,
                            total_cost INTEGER,
                            description TEXT,
                            created_at TIMESTAMP DEFAULT NOW()
                        )
                    """)
                    conn.commit()
            except Exception as e:
                pass
        else:
            self.projects = []

    def get_all(self):
        conn = self._get_conn()
        if conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM projects ORDER BY created_at DESC")
                columns = [desc[0] for desc in cur.description]
                return [dict(zip(columns, row)) for row in cur.fetchall()]
        else:
            return list(self.projects)

    def create(self, title, category, duration_hours, team_size, hourly_rate,
                infrastructure_cost, cloud_services_cost, profit_margin):
        project_id = str(uuid.uuid4())
        labor_cost = duration_hours * team_size * hourly_rate
        total_before_profit = labor_cost + infrastructure_cost + cloud_services_cost
        profit_amount = total_before_profit * profit_margin
        total_cost = int(total_before_profit + profit_amount)

        project = {
            'id': project_id,
            'title': title,
            'category': category,
            'durationHours': duration_hours,
            'teamSize': team_size,
            'hourlyRate': hourly_rate,
            'infrastructureCost': infrastructure_cost,
            'cloudServicesCost': cloud_services_cost,
            'profitMargin': profit_margin,
            'totalCost': total_cost,
            'description': 'Project: ' + title
        }

        conn = self._get_conn()
        if conn:
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO projects 
                        (id, title, category, duration_hours, team_size, hourly_rate,
                         infrastructure_cost, cloud_services_cost, profit_margin, total_cost, description)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (project_id, title, category, duration_hours, team_size,
                          hourly_rate, infrastructure_cost, cloud_services_cost,
                          profit_margin, total_cost, project['description']))
                    conn.commit()
            except Exception as e:
                conn.rollback()
        else:
            self.projects.append(project)

        return project

    def find_similar(self, category):
        conn = self._get_conn()
        if conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, title, duration_hours, total_cost FROM projects WHERE category = %s ORDER BY total_cost DESC LIMIT 5", (category,))
                columns = [desc[0] for desc in cur.description]
                return [dict(zip(columns, row)) for row in cur.fetchall()]
        else:
            return [p for p in self.projects if p['category'] == category]


# Initialize the database
db = ProjectDatabase()

# Pre-load with sample data if database is empty (in-memory mode)
if not app.config.get('DATABASE_URL'):
    if len(db.get_all()) == 0:
        sample_projects = [
            {'id': '1', 'title': '\u0648\u0628\u200c\u0633\u0627\u06cc\u062aEmpresa', 'category': '\u0648\u0628\u200c\u0633\u0627\u06cc\u062a Company',
             'durationHours': 120, 'teamSize': 3, 'hourlyRate': 25000,
             'infrastructureCost': 5000000, 'cloudServicesCost': 2000000, 'profitMargin': 0.2},
            {'id': '2', 'title': '\u0627\u067e\u0644\u06cc\u06a9\u06cc\u0634\u0646 \u0645\u0648\u0628\u0627\u06cc\u0644', 'category': '\u0627\u067e\u0644\u06cc\u06a9\u06cc\u0634\u0646 \u0645\u0648\u0628\u0627\u06cc\u0644',
             'durationHours': 200, 'teamSize': 4, 'hourlyRate': 30000,
             'infrastructureCost': 10000000, 'cloudServicesCost': 5000000, 'profitMargin': 0.25},
            {'id': '3', 'title': '\u0633\u06cc\u0633\u062a\u0645 \u0645\u062f\u06cc\u0631\u06cc\u062a', 'category': '\u0633\u06cc\u0633\u062a\u0645 \u0645\u062f\u06cc\u0631\u06cc\u062a',
             'durationHours': 150, 'teamSize': 3, 'hourlyRate': 28000,
             'infrastructureCost': 3000000, 'cloudServicesCost': 1500000, 'profitMargin': 0.2}
        ]
        for sp in sample_projects:
            labor_cost = sp['durationHours'] * sp['teamSize'] * sp['hourlyRate']
            total_before_profit = labor_cost + sp['infrastructureCost'] + sp['cloudServicesCost']
            sp['totalCost'] = int(total_before_profit + sp['profitMargin'] * total_before_profit)
            db.create(title=sp['title'], category=sp['category'],
                      duration_hours=sp['durationHours'], team_size=sp['teamSize'],
                      hourly_rate=sp['hourlyRate'], infrastructure_cost=sp['infrastructureCost'],
                      cloud_services_cost=sp['cloudServicesCost'], profit_margin=sp['profitMargin'])

        # Apply calculation to all projects
        for p in db.get_all():
            labor_cost = p['durationHours'] * p['teamSize'] * p['hourlyRate']
            total_before_profit = labor_cost + p['infrastructureCost'] + p['cloudServicesCost']
            p['totalCost'] = int(total_before_profit + p['profitMargin'] * total_before_profit)

        print('Sample projects pre-loaded')


def calculate_project_cost(entry):
    """Calculate total cost for a project entry"""
    labor_cost = entry['durationHours'] * entry['teamSize'] * entry['hourlyRate']
    total_before_profit = labor_cost + entry['infrastructureCost'] + entry['cloudServicesCost']
    profit_amount = total_before_profit * entry['profitMargin']
    entry['totalCost'] = int(total_before_profit + profit_amount)
    return entry['totalCost']


# Apply calculation to pre-loaded samples
for p in db.get_all():
    calculate_project_cost(p)


# --- Routes ---

# Landing page
@app.route('/')
def landing():
    return render_template('landing.html', title='استشاره قیمت‌گذاری proyecto')


# Support page
@app.route('/support')
def support():
    return render_template('support.html', title='حمایت و پشتیبانی')


# Project estimation form page
@app.route('/estimate')
def estimate():
    projects = db.get_all()
    return render_template('estimate.html', title='محاسبه قیمت پروژه', projects=projects)


# API: Calculate project price
@app.route('/api/calculate', methods=['POST'])
def api_calculate():
    try:
        data = request.get_json()

        project_title = data.get('projectTitle')
        category = data.get('category', '未分类')
        duration_hours = int(data.get('durationHours', 0))
        team_size = int(data.get('teamSize', 1))
        hourly_rate = int(data.get('hourlyRate', 0))
        infrastructure_cost = int(data.get('infrastructureCost', 0))
        cloud_services_cost = int(data.get('cloudServicesCost', 0))
        profit_margin = float(data.get('profitMargin', 0.2))

        # Validate inputs
        if not project_title or not category or duration_hours <= 0 or team_size <= 0 or hourly_rate <= 0:
            return jsonify({'error': 'لطفاً تمام فیلدهای ضروری را پر کنید', 'success': False}), 400

        # Create new project in database
        new_project = db.create(
            title=project_title,
            category=category,
            duration_hours=duration_hours,
            team_size=team_size,
            hourly_rate=hourly_rate,
            infrastructure_cost=infrastructure_cost,
            cloud_services_cost=cloud_services_cost,
            profit_margin=profit_margin
        )

        # Find similar projects for reference
        similar_projects = db.find_similar(category)

        return jsonify({
            'success': True,
            'project': new_project,
            'similarProjects': similar_projects,
            'message': 'محاسبه موفقیت‌آمیز بود'
        })

    except Exception as e:
        print('Error calculating project cost: ' + str(e))
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'خطا در محاسبه هزینه', 'success': False}), 500


# Get all stored projects for reference
@app.route('/api/projects')
def get_projects():
    projects = db.get_all()
    return jsonify(projects)


# Start server
if __name__ == '__main__':
    print('Server starting on port 3000')
    app.run(host='0.0.0.0', port=3000, debug=True)