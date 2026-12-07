"""Read-only portfolio checks, except for the JSON audit report written under reports/."""
from pathlib import Path
import csv
import json
import statistics
import subprocess
import sys
from collections import Counter
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[2]
checks = []

def check(name, actual, expected):
    checks.append(dict(check=name, actual=actual, expected=expected, status='PASS' if actual == expected else 'FAIL'))

def read_csv(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))

expected_files = ['README.md', 'requirements.txt', 'sql/02_create_tables.sql',
    'sql/analysis/03_analytical_views.sql', 'sql/analysis/04_analytical_queries.sql',
    'notebooks/01_event_ticketing_eda.ipynb', 'reports/sql-analysis/kpi_scorecard.csv',
    'reports/python-analysis/phase_05_python_report.json', 'excel/Bangladesh-Event-Ticketing-Analysis.xlsx',
    'powerbi/Bangladesh-Event-Ticketing-Intelligence.pbix', 'powerbi/screenshots/01-executive-overview.png',
    'reports/Market-Intelligence-Report.md', 'docs/product/Product-Requirements-Document.md',
    'docs/business/Business-Requirements-Addendum.md', 'excel/Competitive-Gap-Analysis.xlsx',
    'excel/Feature-Prioritization.xlsx', 'excel/User-Stories-and-Acceptance-Criteria.xlsx',
    'excel/Product-Roadmap.xlsx', 'excel/Product-Success-Metrics.xlsx', 'excel/Risk-and-Assumption-Register.xlsx',
    'reports/Bangladesh-Event-Ticketing-Intelligence-Report.pdf']
for path in expected_files:
    p = ROOT / path
    check('Nonempty file: ' + path, p.is_file() and p.stat().st_size > 0, True)

counts = {'sources':139,'platforms':5,'events':82,'ticket_tiers':106,'incidents':23,
          'platform_features':60,'reviews':0,'themes':0,'review_themes':0,'evidence':1368}
data = {}
for name, expected in counts.items():
    try:
        data[name] = read_csv(f'data/processed/{name}.csv')
        check('Rows: '+name, len(data[name]), expected)
    except (OSError, UnicodeError, csv.Error) as exc:
        check('Read: '+name, type(exc).__name__, 'Readable CSV')
try:
    tiers = data['ticket_tiers']
    prices = [Decimal(r['price_bdt']) for r in tiers if r['price_bdt'].strip()]
    priced = len({r['event_id'] for r in tiers if r['price_bdt'].strip()})
    coverage = round(Decimal(priced) / len(data['events']) * 100, 2)
    price_q = statistics.quantiles(prices, n=4, method='inclusive')
    feature_counts = Counter(r['available'] for r in data['platform_features'])
    check('Priced events', priced, 49)
    check('Price coverage (%)', str(coverage), '59.76')
    check('Median price (BDT)', str(round(statistics.median(prices),2)), '500.00')
    check('Mean price (BDT)', str(round(statistics.mean(prices),2)), '1635.81')
    check('Price IQR (BDT)', str(round(price_q[2]-price_q[0],2)), '1058.00')
    check('Feature evidence states', dict(feature_counts), {'Y':28,'Unknown':32})
    check('Incident categories', dict(Counter(r['issue_type'] for r in data['incidents'])),
          {'Cancellation / Postponement':7,'Gatecrashing / Security':5,'Refund Dispute':4,'Black Market':2,
           'Data Breach':1,'Cyberattack / Outage':1,'Ticket Scam':1,'Fake Tickets':1,'Other':1})
    source_ids = {r['source_id'] for r in data['sources']}
    for name in ['platforms','events','ticket_tiers','incidents','platform_features','evidence']:
        check('Unresolved source IDs: '+name, sum(r['source_id'] not in source_ids for r in data[name]), 0)
except (KeyError, ValueError, ArithmeticError, statistics.StatisticsError) as exc:
    check('Derived KPI computation', type(exc).__name__, 'Successful')
try:
    score = {r['kpi_id']: r for r in read_csv('reports/sql-analysis/kpi_scorecard.csv')}
    expected = ['82','5','106','500.00','1635.81','59.76','1058.00','23','46.67','46.67',None,None,None,'100.00']
    check('SQL scorecard rows', len(score),14)
    for i,val in enumerate(expected,1):
        k = f'KPI-{i:03}'
        r = score.get(k,{})
        if val is None:
            check(k+' status',r.get('status'),'N/A')
            check(k+' value',r.get('metric_value'),'')
        else:
            check(k+' value',r.get('metric_value'),val)
            check(k+' status',r.get('status'),'Available')
except (OSError, KeyError, csv.Error) as exc:
    check('SQL scorecard read',type(exc).__name__,'Readable CSV')
try:
    proc = subprocess.run(['git','ls-files','-z'],cwd=ROOT,capture_output=True,check=True)
    tracked = proc.stdout.decode('utf-8',errors='replace').split('\0')
    risky = [p for p in tracked if p and (p.split('/')[0] in {'.venv'} or p.startswith(('data/raw/','data/interim/')) or any(x in {'.env','cache.abf','localSettings.json'} for x in p.split('/')) or p.lower().endswith(('.pem','.pfx','.key')))]
    check('Obvious excluded tracked paths',risky,[])
except (OSError,subprocess.CalledProcessError) as exc:
    check('Git tracked-file inspection',type(exc).__name__,'Successful')
report = {'scope':'File presence, snapshot counts, selected calculations, scorecard and obvious tracked paths only',
          'checks':checks,'passed':sum(c['status']=='PASS' for c in checks),'failed':sum(c['status']=='FAIL' for c in checks),
          'limitations':['No live database, Power BI or Excel execution','No source website verification','No comprehensive secrets or Git history scan']}
out = ROOT / 'reports/portfolio-audit.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
for c in checks:
    if c['status']=='FAIL': print(f"FAIL: {c['check']} | actual={c['actual']} | expected={c['expected']}")
print(f"Passed: {report['passed']} | Failed: {report['failed']} | {out}")
sys.exit(1 if report['failed'] else 0)
