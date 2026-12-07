from flask import Flask, render_template, request, jsonify, session
import sqlite3, os, json, re, uuid
from pathlib import Path
from datetime import datetime

BASE=Path(__file__).resolve().parent
DB=BASE/"instance"/"intent_os.db"
DB.parent.mkdir(exist_ok=True)
app=Flask(__name__); app.secret_key=os.environ.get("SECRET_KEY","demo-secret-change-before-deploy")
ROLES={
"Operations Manager":{"products.read","payments.read","payments.retry","reports.read","orders.read","orders.update"},
"Finance Analyst":{"payments.read","payments.retry","reports.read"},
"Sales Associate":{"products.read","orders.read","orders.update"},
"Viewer":{"products.read","payments.read","reports.read","orders.read"}}

def connect():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 c=connect()
 c.executescript("""
 CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,price REAL,rating REAL,stock INTEGER,delivery INTEGER,category TEXT);
 CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY,ref TEXT UNIQUE,customer TEXT,amount REAL,status TEXT,reason TEXT,gateway TEXT,attempts INTEGER,updated TEXT);
 CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,ref TEXT UNIQUE,customer TEXT,item TEXT,status TEXT,total REAL,updated TEXT);
 CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,period TEXT,revenue REAL,orders INTEGER,refunds REAL);
 CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,intent TEXT,role TEXT,status TEXT,plan TEXT,result TEXT,created TEXT);
 CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,run_id TEXT,step TEXT,status TEXT,detail TEXT,created TEXT);
 """)
 if not c.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
  c.executemany("INSERT INTO products(name,price,rating,stock,delivery,category) VALUES(?,?,?,?,?,?)",[
  ("Field Notes Backpack",3499,4.7,28,2,"Travel"),("Weekender Carryall",4299,4.5,14,3,"Travel"),("Metro Daypack",2899,4.3,41,1,"Travel"),("Studio Desk Lamp",2199,4.6,19,2,"Home"),("Arc Wireless Speaker",5999,4.4,9,4,"Electronics")])
  c.executemany("INSERT INTO payments(ref,customer,amount,status,reason,gateway,attempts,updated) VALUES(?,?,?,?,?,?,?,?)",[
  ("PAY-24081","Aarav Mehta",2499,"Failed","Insufficient funds","Razorpay",1,"2026-12-05 11:42"),("PAY-24082","Nisha Rao",1299,"Pending","Bank response delayed","Cashfree",2,"2026-12-05 12:08"),("PAY-24083","Kabir Shah",5999,"Failed","Authentication expired","Razorpay",2,"2026-12-04 16:21"),("PAY-24084","Meera Das",899,"Paid","Captured successfully","Cashfree",1,"2026-12-06 09:15")])
  c.executemany("INSERT INTO orders(ref,customer,item,status,total,updated) VALUES(?,?,?,?,?,?)",[
  ("ORD-7104","Aarav Mehta","Field Notes Backpack","Processing",3499,"2026-12-05 10:20"),("ORD-7105","Nisha Rao","Studio Desk Lamp","Dispatched",2199,"2026-12-04 15:10"),("ORD-7106","Kabir Shah","Arc Wireless Speaker","On hold",5999,"2026-12-06 08:45")])
  c.executemany("INSERT INTO reports(period,revenue,orders,refunds) VALUES(?,?,?,?)",[
  ("November 2026",842600,318,18400),("October 2026",798300,294,16200),("September 2026",756900,281,14900)])
 c.commit(); c.close()
init()

def role(): return session.get("role","Operations Manager")
def allowed(p): return p in ROLES[role()]
def event(c,r,s,st,d): c.execute("INSERT INTO events(run_id,step,status,detail,created) VALUES(?,?,?,?,?)",(r,s,st,d,datetime.now().isoformat(timespec="seconds")))

def interpret(t):
 low=t.lower(); plan={"kind":None,"title":"","summary":"","actions":[],"entities":{},"clarify":None}
 if any(x in low for x in ["compare","comparison","which product"]):
  plan.update(kind="products",title="Compare products",summary="Compare catalogue items across price, customer rating, stock and delivery.",actions=[
  ("Read catalogue","products.read",False,"Load matching product records and key attributes."),
  ("Build comparison","products.read",False,"Arrange the results in a side-by-side comparison.")])
 elif any(x in low for x in ["payment","transaction","failed","failure","retry"]):
  m=re.search(r"PAY[- ]?\d{4,}",t,re.I); plan["entities"]["ref"]=m.group().replace(" ","-").upper() if m else None
  plan.update(kind="payment",title="Investigate payment",summary="Inspect the transaction response and determine the safest recovery path.",actions=[
  ("Read payment record","payments.read",False,"Load transaction status, amount, attempts and gateway response."),
  ("Check recovery eligibility","payments.read",False,"Check retry rules and attempt limits.")])
  if "retry" in low: plan["actions"].append(("Record retry request","payments.retry",True,"Record one controlled retry attempt in the demo gateway."))
 elif any(x in low for x in ["report","last month","monthly","revenue","sales summary"]):
  plan.update(kind="report",title="Prepare monthly report",summary="Use the latest completed reporting period and calculate month-on-month movement.",actions=[
  ("Load reporting period","reports.read",False,"Read the previous completed month and stored figures."),
  ("Calculate movements","reports.read",False,"Compare revenue, orders and refunds with the preceding month."),
  ("Prepare report","reports.read",False,"Assemble the figures and source period into a report.")])
 elif any(x in low for x in ["order","dispatch","put on hold","release"]):
  m=re.search(r"ORD[- ]?\d{4,}",t,re.I); plan["entities"]["ref"]=m.group().replace(" ","-").upper() if m else None
  plan.update(kind="order",title="Review order",summary="Inspect the order and apply a requested status change after approval.",actions=[
  ("Read order record","orders.read",False,"Load customer, item, amount and current status.")])
  if "hold" in low: plan["actions"].append(("Place order on hold","orders.update",True,"Change the order status to On hold."))
  elif "release" in low or "processing" in low: plan["actions"].append(("Release order","orders.update",True,"Move the order to Processing."))
 else: plan["clarify"]="I can compare products, investigate payments, prepare monthly reports or review orders. Tell me which outcome you need."
 return plan

@app.get("/")
def home(): return render_template("index.html",role=role())
@app.get("/api/bootstrap")
def bootstrap():
 c=connect(); stats={k:c.execute(q).fetchone()[0] for k,q in {"products":"SELECT COUNT(*) FROM products","payments":"SELECT COUNT(*) FROM payments WHERE status IN ('Failed','Pending')","orders":"SELECT COUNT(*) FROM orders","reports":"SELECT COUNT(*) FROM reports"}.items()}
 runs=[dict(x) for x in c.execute("SELECT id,intent,status,created FROM runs ORDER BY created DESC LIMIT 8")]; c.close()
 return jsonify(stats=stats,runs=runs,role=role(),roles=list(ROLES))
@app.post("/api/role")
def set_role():
 r=request.json.get("role")
 if r not in ROLES:return jsonify(error="Unknown role"),400
 session["role"]=r; return jsonify(role=r)
@app.post("/api/interpret")
def plan():
 t=request.json.get("intent","").strip(); p=interpret(t); rid=uuid.uuid4().hex[:8].upper()
 checks=[{"label":a[0],"permission":a[1],"allowed":allowed(a[1])} for a in p["actions"]]
 c=connect(); status="Needs clarification" if p["clarify"] else "Awaiting approval"
 c.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?)",(rid,t,role(),status,json.dumps(p),"{}",datetime.now().isoformat(timespec="seconds")))
 event(c,rid,"Intent interpretation","complete" if not p["clarify"] else "clarification",p["clarify"] or "Mapped request to "+str(p["kind"]))
 for x in checks:event(c,rid,"Permission check","allowed" if x["allowed"] else "blocked",x["label"]+" · "+x["permission"])
 c.commit();c.close()
 return jsonify(run_id=rid,plan=p,checks=checks,status=status)
@app.post("/api/execute/<rid>")
def execute(rid):
 c=connect(); row=c.execute("SELECT * FROM runs WHERE id=?",(rid,)).fetchone()
 if not row:c.close();return jsonify(error="Workflow not found"),404
 p=json.loads(row["plan"]); checks=[a for a in p["actions"] if not allowed(a[1])]
 if p["clarify"]:c.close();return jsonify(error=p["clarify"]),400
 if checks:
  c.execute("UPDATE runs SET status='Blocked by permissions' WHERE id=?",(rid,));event(c,rid,"Execution gate","blocked","Missing permission: "+", ".join(a[1] for a in checks));c.commit();c.close()
  return jsonify(error="Your role does not have permission for every step. No action was executed."),403
 kind=p["kind"]; ref=p["entities"].get("ref"); result={"kind":kind,"data":{},"message":""}
 if kind=="products":
  all_rows=[dict(x) for x in c.execute("SELECT * FROM products ORDER BY rating DESC")]
  requested=re.findall(r"(?:compare|between)\\s+(.+)", row["intent"].lower()) if False else []
  # Match any catalogue product names explicitly mentioned in the user's request.
  source=row["intent"].lower()
  matches=[x for x in all_rows if x["name"].lower() in source]
  rows=matches if len(matches)>=2 else all_rows[:5]
  result["data"]["products"]=rows;result["message"]=f"Compared {len(rows)} catalogue items."
  event(c,rid,"Catalogue lookup","verified",f"{len(rows)} records returned")
 elif kind=="payment":
  row=c.execute("SELECT * FROM payments WHERE ref=?",(ref,)).fetchone() if ref else c.execute("SELECT * FROM payments WHERE status IN ('Failed','Pending') ORDER BY updated DESC LIMIT 1").fetchone()
  pay=dict(row) if row else None
  if pay:
   pay["retry_eligible"]=pay["status"]=="Failed" and pay["attempts"]<3 and pay["reason"]!="Insufficient funds"
   pay["recommendation"]="Retry can be considered after customer confirmation." if pay["retry_eligible"] else "Do not retry automatically. Resolve the bank/customer issue or wait for the pending response."
   result["data"]["payment"]=pay;result["message"]=f"Payment {pay['ref']} inspected."
   if any(a[2] for a in p["actions"]):
    if pay["retry_eligible"]:
     c.execute("UPDATE payments SET attempts=attempts+1,updated=? WHERE ref=?",(datetime.now().isoformat(timespec="seconds"),pay["ref"]))
     pay["attempts"]+=1;event(c,rid,"Retry request","executed","Demo retry recorded; no external payment provider is connected.")
    else:result["message"]+=" Retry was not performed because the transaction is not eligible."
  else:result["message"]="No matching payment record was found."
  event(c,rid,"Payment lookup","verified" if pay else "warning",result["message"])
 elif kind=="report":
  rows=c.execute("SELECT * FROM reports ORDER BY id DESC LIMIT 2").fetchall()
  if rows:
   a=dict(rows[0]);b=dict(rows[1])
   pct=lambda x,y:round((x-y)*100/y,1) if y else 0
   result["data"]["report"]={"current":a,"previous":b,"revenue_change":pct(a["revenue"],b["revenue"]),"orders_change":pct(a["orders"],b["orders"]),"refund_change":pct(a["refunds"],b["refunds"])}
   result["message"]="Prepared "+a["period"]+" report using stored figures."
  else:result["message"]="No reporting periods are available."
  event(c,rid,"Reporting query","verified",result["message"])
 elif kind=="order":
  row=c.execute("SELECT * FROM orders WHERE ref=?",(ref,)).fetchone() if ref else c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1").fetchone()
  order=dict(row) if row else None
  if order:
   mutation=next((a for a in p["actions"] if a[2]),None)
   if mutation:
    new="On hold" if "hold" in mutation[0].lower() else "Processing"
    c.execute("UPDATE orders SET status=?,updated=? WHERE ref=?",(new,datetime.now().isoformat(timespec="seconds"),order["ref"]))
    event(c,rid,"Order update","executed",order["ref"]+" → "+new)
    order["status"]=new
   verify=c.execute("SELECT status FROM orders WHERE ref=?",(order["ref"],)).fetchone()
   result["data"]["order"]=order;result["data"]["verified_status"]=verify["status"] if verify else None
   event(c,rid,"State verification","verified" if verify and verify["status"]==order["status"] else "failed","Persisted state: "+str(verify["status"] if verify else "missing"))
   result["message"]="Order "+order["ref"]+" found. State verified."
  else:result["message"]="No matching order record was found.";event(c,rid,"Order lookup","warning",result["message"])
 c.execute("UPDATE runs SET status='Completed',result=? WHERE id=?",(json.dumps(result),rid));c.commit();c.close()
 return jsonify(status="Completed",result=result)
@app.get("/api/records")
def records():
 c=connect(); out={k:[dict(x) for x in c.execute(q)] for k,q in {"products":"SELECT * FROM products","payments":"SELECT * FROM payments ORDER BY id DESC","orders":"SELECT * FROM orders ORDER BY id DESC"}.items()};c.close();return jsonify(out)
@app.get("/api/history")
def history():
 c=connect();runs=[dict(x) for x in c.execute("SELECT * FROM runs ORDER BY created DESC LIMIT 30")];events=[dict(x) for x in c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 100")];c.close()
 for r in runs:
  r["plan"]=json.loads(r["plan"]);r["result"]=json.loads(r["result"])
 return jsonify(runs=runs,events=events)
if __name__=="__main__":app.run(debug=True,port=5000)
