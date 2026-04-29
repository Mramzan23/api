import base64 as _b64

@app.route("/api/test")
def api_test():
    return {"status": "ok"}

@app.route("/api/faces")
def api_faces():
    k = request.headers.get("X-API-KEY","")
    if k != "SCHOOL_SECRET_2024": return {"error":"no"},401
    db = get_db()
    s = db.execute("SELECT roll_no,name,role,class_grade,face_encoding FROM members WHERE face_encoding IS NOT NULL").fetchall()
    t = db.execute("SELECT employee_id AS roll_no,name,'Teacher' AS role,class_grade,face_encoding FROM teachers WHERE face_encoding IS NOT NULL AND status='Active'").fetchall()
    db.close()
    faces = []
    for r in list(s)+list(t):
        if r["face_encoding"]:
            faces.append({"roll_no":r["roll_no"],"name":r["name"],"role":r["role"],"class_grade":r["class_grade"] or "","face_encoding":_b64.b64encode(bytes(r["face_encoding"])).decode()})
    return {"faces":faces,"count":len(faces)}

@app.route("/api/attendance/mark", methods=["POST"])
def api_att():
    k = request.headers.get("X-API-KEY","")
    if k != "SCHOOL_SECRET_2024": return {"error":"no"},401
    d = request.get_json(); rn = d.get("roll_no",""); rl = d.get("role","Student")
    if not rn: return {"error":"no roll"},400
    ns = datetime.now().strftime("%I:%M %p"); td = date.today().strftime("%Y-%m-%d")
    db = get_db(); it = rl.strip().lower()=="teacher"
    s=i=o=st=""
    if it:
        row=db.execute("SELECT in_time,out_time FROM teacher_attendance WHERE employee_id=? AND date=?",(rn,td)).fetchone()
        if not row:
            db.execute("INSERT INTO teacher_attendance(employee_id,date,in_time,out_time,duration) VALUES(?,?,?,?,?)",(rn,td,ns,"--:--","--")); db.commit(); s="CHECKED IN";i=ns;o="--:--";st="--"
        elif not row["out_time"] or row["out_time"] in("","--:--"):
            i=row["in_time"];o=ns;st=_cs(i,o);db.execute("UPDATE teacher_attendance SET out_time=?,duration=? WHERE employee_id=? AND date=?",(o,st,rn,td));db.commit();s="CHECKED OUT"
        else: s="LEFT SCHOOL";i=row["in_time"];o=row["out_time"];st=_cs(i,o)
        p=db.execute("SELECT photo FROM teachers WHERE employee_id=?",(rn,)).fetchone()
    else:
        row=db.execute("SELECT in_time,out_time FROM attendance WHERE roll_no=? AND date=?",(rn,td)).fetchone()
        if not row:
            db.execute("INSERT INTO attendance(roll_no,date,in_time,out_time,duration) VALUES(?,?,?,?,?)",(rn,td,ns,"--:--","--"));db.commit();s="CHECKED IN";i=ns;o="--:--";st="--"
        elif not row["out_time"] or row["out_time"] in("","--:--"):
            i=row["in_time"];o=ns;st=_cs(i,o);db.execute("UPDATE attendance SET out_time=?,duration=? WHERE roll_no=? AND date=?",(o,st,rn,td));db.commit();s="CHECKED OUT"
        else: s="LEFT SCHOOL";i=row["in_time"];o=row["out_time"];st=_cs(i,o)
        p=db.execute("SELECT photo FROM members WHERE roll_no=?",(rn,)).fetchone()
    db.close()
    pb=""
    if p and p["photo"]: pb=_b64.b64encode(bytes(p["photo"])).decode()
    return {"status":s,"roll_no":rn,"role":rl,"in_time":i,"out_time":o,"stay":st,"photo":pb}

def _cs(i,o):
    try:
        from datetime import datetime as _dt
        d=_dt.strptime(o.strip(),"%I:%M %p")-_dt.strptime(i.strip(),"%I:%M %p")
        if d.total_seconds()<0: return "--"
        h,r=divmod(int(d.total_seconds()),3600);return f"{h}h {r//60}m"
    except: return "--"