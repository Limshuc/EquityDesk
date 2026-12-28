import os, sqlite3, time, json, urllib.parse, urllib.request
from pathlib import Path
from datetime import date, timedelta
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

BASE=Path(__file__).resolve().parent
load_dotenv(BASE/'.env')
DB=Path(os.getenv('EQUITYDESK_DB_PATH',str(BASE/'prices.db')))
app=FastAPI(title='EquityDesk public pilot')
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

def db():
    con=sqlite3.connect(DB)
    con.execute('CREATE TABLE IF NOT EXISTS prices (symbol TEXT, day TEXT, close REAL, adjusted REAL, PRIMARY KEY(symbol,day))')
    con.execute('CREATE TABLE IF NOT EXISTS refresh (symbol TEXT PRIMARY KEY, checked INTEGER)')
    return con

@app.get('/')
def home():return FileResponse(BASE/'static'/'index.html')

@app.get('/api/health')
def health():return {'ok':True,'api_key_configured':bool(os.getenv('ALPHA_VANTAGE_KEY'))}

@app.get('/api/prices/{symbol}')
def prices(symbol:str):
    symbol=symbol.upper().strip()
    if not symbol or len(symbol)>25 or not all(c.isalnum() or c in '.^-' for c in symbol):raise HTTPException(400,'Invalid ticker')
    con=db()
    last=con.execute('SELECT checked FROM refresh WHERE symbol=?',(symbol,)).fetchone()
    count=con.execute('SELECT COUNT(*) FROM prices WHERE symbol=?',(symbol,)).fetchone()[0]
    stale=not last or time.time()-last[0]>86400
    note='Cached data'; error=None
    budget=con.execute("SELECT COUNT(*) FROM refresh WHERE checked >= ?",(int(time.time())-86400,)).fetchone()[0]
    if (stale or count==0) and budget < 20 and os.getenv('ALPHA_VANTAGE_KEY'):
        try:
            query=urllib.parse.urlencode({'function':'TIME_SERIES_DAILY_ADJUSTED','symbol':symbol,'outputsize':'full','apikey':os.environ['ALPHA_VANTAGE_KEY']})
            req=urllib.request.Request('https://www.alphavantage.co/query?'+query,headers={'User-Agent':'EquityDeskPilot/1.0'})
            with urllib.request.urlopen(req,timeout=18) as res:payload=json.load(res)
            series=payload.get('Time Series (Daily)')
            if not isinstance(series,dict):raise ValueError(payload.get('Information') or payload.get('Note') or payload.get('Error Message') or 'No adjusted daily series returned; endpoint may require premium access')
            with con:
                for day,p in series.items():
                    if day<'2010-01-01' or day>'2026-12-24':continue
                    con.execute('INSERT OR REPLACE INTO prices VALUES (?,?,?,?)',(symbol,day,float(p['4. close']),float(p.get('5. adjusted close',p['4. close']))))
                con.execute('INSERT OR REPLACE INTO refresh VALUES (?,?)',(symbol,int(time.time())))
            note='Updated from Alpha Vantage'
        except Exception as exc:
            error=str(exc)[:250]
            note='API unavailable; showing cache' if count else 'No usable data'
    elif not os.getenv('ALPHA_VANTAGE_KEY'):note='No API key configured; cached data only'
    elif budget >= 20:note='Daily fetch budget reserved; cached data only'
    rows=con.execute('SELECT day,close,adjusted FROM prices WHERE symbol=? ORDER BY day',(symbol,)).fetchall()
    con.close()
    return {'symbol':symbol,'source':'Alpha Vantage','status':note,'error':error,'records':[{'date':r[0],'close':r[1],'adjusted':r[2]} for r in rows]}
