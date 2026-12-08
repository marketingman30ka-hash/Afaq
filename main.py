import os
import json
import uuid
import shutil
from datetime import datetime
from typing import Dict, List
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import openpyxl

from database import engine, Base, get_db, SessionLocal
import models, schemas, seed

Base.metadata.create_all(bind=engine)
with SessionLocal() as _db:
    seed.seed_if_empty(_db)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="منصة آفاق التعليمية API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"

@app.get("/")
def serve_frontend():
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    return {"message": "Afaq LMS FastAPI is running. Visit /docs for Swagger UI."}


# -------------------- BOOTSTRAP & SYNC HELPERS --------------------
@app.get("/api/v1/bootstrap")
def bootstrap_state(db: Session = Depends(get_db)):
    years = [{"id": y.id, "name": y.name, "isActive": y.is_active} for y in db.query(models.AcademicYear).all()]
    semesters = [{"id": s.id, "name": s.name, "yearId": s.year_id or "", "isActive": s.is_active} for s in db.query(models.Semester).all()]
    levels = [{"id": l.id, "name": l.name, "order": l.order} for l in db.query(models.Level).order_by(models.Level.order).all()]
    majors = [{
        "id": m.id, "name": m.name, "code": m.code, "hasSections": m.has_sections,
        "sections": [{"id": s.id, "name": s.name} for s in m.sections]
    } for m in db.query(models.Major).all()]
    courses = [{
        "id": c.id, "code": c.code, "name": c.name, "majorId": c.major_id,
        "levelId": c.level_id, "semesterId": c.semester_id, "credits": c.credits
    } for c in db.query(models.Course).all()]
    users = [{
        "id": u.id, "name": u.name, "username": u.username, "password": u.password,
        "role": u.role, "email": u.email, "specialty": u.specialty, "active": u.active
    } for u in db.query(models.User).all()]
    carry_map: Dict[str, List[str]] = {}
    for c in db.query(models.StudentCarryover).all():
        carry_map.setdefault(c.student_id, []).append(c.course_id)
    students = [{
        "id": st.id, "academicId": st.academic_id, "name": st.name,
        "majorId": st.major_id, "sectionId": st.section_id or "", "levelId": st.level_id,
        "carryoverCourseIds": carry_map.get(st.id, []), "active": st.active
    } for st in db.query(models.Student).all()]
    schedules = [{
        "id": s.id, "courseId": s.course_id, "instructorId": s.instructor_id,
        "day": s.day, "time": s.time, "room": s.room, "isShared": s.is_shared,
        "targets": [{"majorId": t.major_id, "sectionId": t.section_id or "", "levelId": t.level_id} for t in s.targets]
    } for s in db.query(models.Schedule).all()]
    lectures = [{
        "id": l.id, "courseId": l.course_id, "instructorId": l.instructor_id,
        "title": l.title, "description": l.description, "status": l.status,
        "isLiveNow": l.is_live_now, "createdAt": l.created_at, "videoDurationSec": l.video_duration_sec,
        "contents": [{"id": c.id, "type": c.type, "name": c.name, "size": c.size, "url": c.url} for c in l.contents]
    } for l in db.query(models.Lecture).all()]
    tracking: Dict[str, Dict[str, dict]] = {}
    for tr in db.query(models.LectureTracking).all():
        tracking.setdefault(tr.lecture_id, {})[tr.student_id] = {
            "attendedLive": tr.attended_live, "watchedVideo": tr.watched_video,
            "watchSeconds": tr.watch_seconds, "viewedContentIds": json.loads(tr.viewed_content_ids or "[]"),
            "lastActive": tr.last_active
        }
    assignments = [{
        "id": a.id, "courseId": a.course_id, "instructorId": a.instructor_id,
        "title": a.title, "description": a.description, "dueDate": a.due_date,
        "maxGrade": a.max_grade, "createdAt": a.created_at
    } for a in db.query(models.Assignment).all()]
    submissions: Dict[str, Dict[str, dict]] = {}
    for sub in db.query(models.AssignmentSubmission).all():
        submissions.setdefault(sub.assignment_id, {})[sub.student_id] = {
            "text": sub.text, "fileName": sub.file_name, "fileUrl": sub.file_url,
            "submittedAt": sub.submitted_at, "grade": sub.grade, "feedback": sub.feedback
        }
    permissions = {r.role: json.loads(r.permissions_json) for r in db.query(models.RolePermission).all()}
    return {
        "years": years, "semesters": semesters, "levels": levels, "majors": majors,
        "courses": courses, "users": users, "students": students, "schedules": schedules,
        "lectures": lectures, "tracking": tracking, "assignments": assignments,
        "submissions": submissions, "permissions": permissions, "liveChat": {}
    }

@app.put("/api/v1/years/{item_id}/activate")
def activate_year(item_id: str, db: Session = Depends(get_db)):
    db.query(models.AcademicYear).update({models.AcademicYear.is_active: False})
    db.query(models.AcademicYear).filter(models.AcademicYear.id == item_id).update({models.AcademicYear.is_active: True})
    db.commit()
    return {"ok": True}

@app.put("/api/v1/semesters/{item_id}/activate")
def activate_semester(item_id: str, db: Session = Depends(get_db)):
    db.query(models.Semester).update({models.Semester.is_active: False})
    db.query(models.Semester).filter(models.Semester.id == item_id).update({models.Semester.is_active: True})
    db.commit()
    return {"ok": True}

@app.delete("/api/v1/lectures/{lec_id}/contents/{cnt_id}")
def delete_lecture_content(lec_id: str, cnt_id: str, db: Session = Depends(get_db)):
    db.query(models.LectureContent).filter_by(lecture_id=lec_id, id=cnt_id).delete()
    db.commit()
    return {"ok": True}

@app.delete("/api/v1/users/{user_id}")
def delete_user(user_id: str, db: Session = Depends(get_db)):
    db.query(models.User).filter(models.User.id == user_id).delete()
    db.commit()
    return {"ok": True}

@app.post("/api/v1/users/{user_id}/toggle-active")
def toggle_user_active_api(user_id: str, db: Session = Depends(get_db)):
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u: raise HTTPException(404, "Not found")
    u.active = not u.active
    db.commit()
    return {"active": u.active}

@app.post("/api/v1/students/import-json")
def import_students_json(items: List[schemas.StudentIn], db: Session = Depends(get_db)):
    added = 0
    for item in items:
        if db.query(models.Student).filter(models.Student.academic_id == item.academic_id).first():
            continue
        db.add(models.Student(id=new_id("st"), **item.model_dump()))
        added += 1
    db.commit()
    return {"imported": added}

@app.post("/api/v1/courses/import-json")
def import_courses_json(items: List[schemas.CourseIn], db: Session = Depends(get_db)):
    added = 0
    for item in items:
        if db.query(models.Course).filter(models.Course.code == item.code).first():
            continue
        db.add(models.Course(id=new_id("c"), **item.model_dump()))
        added += 1
    db.commit()
    return {"imported": added}

# -------------------- AUTH --------------------
@app.post("/api/v1/auth/login")
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(
        models.User.username == payload.username,
        models.User.password == payload.password,
        models.User.active == True
    ).first()
    if user:
        return {"id": user.id, "name": user.name, "username": user.username, "role": user.role}

    stu = db.query(models.Student).filter(
        models.Student.academic_id == payload.username,
        models.Student.academic_id == payload.password,
        models.Student.active == True
    ).first()
    if stu:
        return {
            "id": stu.id, "name": stu.name, "username": stu.academic_id, "role": "student",
            "student_data": {"id": stu.id, "academic_id": stu.academic_id, "major_id": stu.major_id, "section_id": stu.section_id, "level_id": stu.level_id}
        }
    raise HTTPException(status_code=401, detail="بيانات الدخول غير صحيحة")

# -------------------- ACADEMIC STRUCTURE --------------------
@app.get("/api/v1/years")
def list_years(db: Session = Depends(get_db)):
    return db.query(models.AcademicYear).all()

@app.post("/api/v1/years")
def create_year(item: schemas.SimpleItemIn, db: Session = Depends(get_db)):
    obj = models.AcademicYear(id=new_id("y"), name=item.name, is_active=bool(item.is_active))
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@app.put("/api/v1/years/{item_id}")
def update_year(item_id: str, item: schemas.SimpleItemIn, db: Session = Depends(get_db)):
    obj = db.query(models.AcademicYear).filter(models.AcademicYear.id == item_id).first()
    if not obj: raise HTTPException(404, "Not found")
    obj.name = item.name
    if item.is_active:
        db.query(models.AcademicYear).update({models.AcademicYear.is_active: False})
        obj.is_active = True
    db.commit(); db.refresh(obj)
    return obj

@app.delete("/api/v1/years/{item_id}")
def delete_year(item_id: str, db: Session = Depends(get_db)):
    db.query(models.AcademicYear).filter(models.AcademicYear.id == item_id).delete()
    db.commit()
    return {"ok": True}

@app.get("/api/v1/semesters")
def list_semesters(db: Session = Depends(get_db)):
    return db.query(models.Semester).all()

@app.post("/api/v1/semesters")
def create_semester(item: schemas.SimpleItemIn, db: Session = Depends(get_db)):
    obj = models.Semester(id=new_id("s"), name=item.name, year_id=item.year_id, is_active=bool(item.is_active))
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@app.put("/api/v1/semesters/{item_id}")
def update_semester(item_id: str, item: schemas.SimpleItemIn, db: Session = Depends(get_db)):
    obj = db.query(models.Semester).filter(models.Semester.id == item_id).first()
    if not obj: raise HTTPException(404, "Not found")
    obj.name = item.name
    if item.is_active:
        db.query(models.Semester).update({models.Semester.is_active: False})
        obj.is_active = True
    db.commit(); db.refresh(obj)
    return obj

@app.delete("/api/v1/semesters/{item_id}")
def delete_semester(item_id: str, db: Session = Depends(get_db)):
    db.query(models.Semester).filter(models.Semester.id == item_id).delete()
    db.commit()
    return {"ok": True}

@app.get("/api/v1/levels")
def list_levels(db: Session = Depends(get_db)):
    return db.query(models.Level).order_by(models.Level.order).all()

@app.post("/api/v1/levels")
def create_level(item: schemas.SimpleItemIn, db: Session = Depends(get_db)):
    obj = models.Level(id=new_id("lvl"), name=item.name, order=item.order or 1)
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@app.put("/api/v1/levels/{item_id}")
def update_level(item_id: str, item: schemas.SimpleItemIn, db: Session = Depends(get_db)):
    obj = db.query(models.Level).filter(models.Level.id == item_id).first()
    if not obj: raise HTTPException(404, "Not found")
    obj.name = item.name
    db.commit(); db.refresh(obj)
    return obj

@app.delete("/api/v1/levels/{item_id}")
def delete_level(item_id: str, db: Session = Depends(get_db)):
    db.query(models.Level).filter(models.Level.id == item_id).delete()
    db.commit()
    return {"ok": True}

@app.get("/api/v1/majors")
def list_majors(db: Session = Depends(get_db)):
    majors = db.query(models.Major).all()
    return [{"id": m.id, "name": m.name, "code": m.code, "has_sections": m.has_sections, "sections": [{"id": s.id, "name": s.name} for s in m.sections]} for m in majors]

@app.post("/api/v1/majors")
def create_major(payload: schemas.MajorIn, db: Session = Depends(get_db)):
    m = models.Major(id=new_id("m"), name=payload.name, code=payload.code.upper(), has_sections=payload.has_sections)
    db.add(m)
    if payload.has_sections and payload.sections:
        for sec_name in payload.sections:
            db.add(models.Section(id=new_id("sec"), name=sec_name, major_id=m.id))
    db.commit()
    return {"id": m.id, "name": m.name, "code": m.code}

@app.put("/api/v1/majors/{major_id}")
def update_major(major_id: str, payload: schemas.MajorIn, db: Session = Depends(get_db)):
    m = db.query(models.Major).filter(models.Major.id == major_id).first()
    if not m: raise HTTPException(404, "Not found")
    m.name = payload.name; m.code = payload.code.upper(); m.has_sections = payload.has_sections
    db.commit()
    return {"ok": True}

@app.delete("/api/v1/majors/{major_id}")
def delete_major(major_id: str, db: Session = Depends(get_db)):
    m = db.query(models.Major).filter(models.Major.id == major_id).first()
    if m: db.delete(m); db.commit()
    return {"ok": True}

@app.post("/api/v1/majors/{major_id}/sections")
def add_section(major_id: str, payload: schemas.SectionIn, db: Session = Depends(get_db)):
    s = models.Section(id=new_id("sec"), name=payload.name, major_id=major_id)
    db.add(s); db.commit(); db.refresh(s)
    return s

@app.put("/api/v1/sections/{sec_id}")
def update_section(sec_id: str, payload: schemas.SectionIn, db: Session = Depends(get_db)):
    s = db.query(models.Section).filter(models.Section.id == sec_id).first()
    if not s: raise HTTPException(404, "Not found")
    s.name = payload.name; db.commit()
    return {"ok": True}

@app.delete("/api/v1/sections/{sec_id}")
def delete_section(sec_id: str, db: Session = Depends(get_db)):
    db.query(models.Section).filter(models.Section.id == sec_id).delete()
    db.commit()
    return {"ok": True}

# -------------------- COURSES & EXCEL IMPORT --------------------
@app.get("/api/v1/courses")
def list_courses(db: Session = Depends(get_db)):
    return db.query(models.Course).all()

@app.post("/api/v1/courses")
def create_course(payload: schemas.CourseIn, db: Session = Depends(get_db)):
    c = models.Course(id=new_id("c"), **payload.model_dump())
    db.add(c); db.commit(); db.refresh(c)
    return c

@app.put("/api/v1/courses/{course_id}")
def update_course(course_id: str, payload: schemas.CourseIn, db: Session = Depends(get_db)):
    c = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not c: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump().items(): setattr(c, k, v)
    db.commit(); db.refresh(c)
    return c

@app.delete("/api/v1/courses/{course_id}")
def delete_course(course_id: str, db: Session = Depends(get_db)):
    db.query(models.Course).filter(models.Course.id == course_id).delete()
    db.commit()
    return {"ok": True}

@app.post("/api/v1/courses/import-excel")
async def import_courses_excel(file: UploadFile = File(...), db: Session = Depends(get_db)):
    wb = openpyxl.load_workbook(file.file, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return {"imported": 0}
    headers = [str(h or "").strip() for h in rows[0]]
    majors = {m.name: m.id for m in db.query(models.Major).all()}
    levels = {l.name: l.id for l in db.query(models.Level).all()}
    sems = {s.name: s.id for s in db.query(models.Semester).all()}
    added = 0
    for row in rows[1:]:
        rec = dict(zip(headers, row))
        code = str(rec.get("رمز_المقرر") or rec.get("code") or "").strip().upper()
        name = str(rec.get("اسم_المقرر") or rec.get("name") or "").strip()
        if not code or not name or db.query(models.Course).filter(models.Course.code == code).first():
            continue
        db.add(models.Course(
            id=new_id("c"), code=code, name=name,
            major_id=majors.get(str(rec.get("التخصص") or "").strip(), next(iter(majors.values()), "")),
            level_id=levels.get(str(rec.get("المستوى") or "").strip(), next(iter(levels.values()), "")),
            semester_id=sems.get(str(rec.get("الفصل") or "").strip(), next(iter(sems.values()), "")),
            credits=int(rec.get("الساعات") or rec.get("credits") or 3)
        ))
        added += 1
    db.commit()
    return {"imported": added}

# -------------------- SCHEDULES (SHARED LECTURES) --------------------
@app.get("/api/v1/schedules")
def list_schedules(db: Session = Depends(get_db)):
    schs = db.query(models.Schedule).all()
    return [{
        "id": s.id, "course_id": s.course_id, "instructor_id": s.instructor_id,
        "day": s.day, "time": s.time, "room": s.room, "is_shared": s.is_shared,
        "targets": [{"major_id": t.major_id, "section_id": t.section_id, "level_id": t.level_id} for t in s.targets]
    } for s in schs]

@app.post("/api/v1/schedules")
def create_schedule(payload: schemas.ScheduleIn, db: Session = Depends(get_db)):
    s = models.Schedule(
        id=new_id("sch"), course_id=payload.course_id, instructor_id=payload.instructor_id,
        day=payload.day, time=payload.time, room=payload.room, is_shared=len(payload.targets) > 1
    )
    db.add(s)
    for t in payload.targets:
        db.add(models.ScheduleTarget(schedule_id=s.id, **t.model_dump()))
    db.commit()
    return {"id": s.id, "is_shared": s.is_shared}

@app.put("/api/v1/schedules/{sch_id}")
def update_schedule(sch_id: str, payload: schemas.ScheduleIn, db: Session = Depends(get_db)):
    s = db.query(models.Schedule).filter(models.Schedule.id == sch_id).first()
    if not s: raise HTTPException(404, "Not found")
    s.course_id = payload.course_id; s.instructor_id = payload.instructor_id
    s.day = payload.day; s.time = payload.time; s.room = payload.room
    s.is_shared = len(payload.targets) > 1
    db.query(models.ScheduleTarget).filter(models.ScheduleTarget.schedule_id == sch_id).delete()
    for t in payload.targets:
        db.add(models.ScheduleTarget(schedule_id=sch_id, **t.model_dump()))
    db.commit()
    return {"ok": True}

@app.delete("/api/v1/schedules/{sch_id}")
def delete_schedule(sch_id: str, db: Session = Depends(get_db)):
    s = db.query(models.Schedule).filter(models.Schedule.id == sch_id).first()
    if s: db.delete(s); db.commit()
    return {"ok": True}

# -------------------- STUDENTS (IMPORT, BULK DELETE, TRANSFER, CARRYOVER) --------------------
@app.get("/api/v1/students")
def list_students(db: Session = Depends(get_db)):
    students = db.query(models.Student).all()
    carry_map: Dict[str, List[str]] = {}
    for c in db.query(models.StudentCarryover).all():
        carry_map.setdefault(c.student_id, []).append(c.course_id)
    return [{
        "id": st.id, "academic_id": st.academic_id, "name": st.name,
        "major_id": st.major_id, "section_id": st.section_id, "level_id": st.level_id,
        "active": st.active, "carryover_course_ids": carry_map.get(st.id, [])
    } for st in students]

@app.post("/api/v1/students")
def create_student(payload: schemas.StudentIn, db: Session = Depends(get_db)):
    if db.query(models.Student).filter(models.Student.academic_id == payload.academic_id).first():
        raise HTTPException(400, "الرقم الأكاديمي مسجل مسبقاً")
    st = models.Student(id=new_id("st"), **payload.model_dump())
    db.add(st); db.commit(); db.refresh(st)
    return st

@app.put("/api/v1/students/{stu_id}")
def update_student(stu_id: str, payload: schemas.StudentIn, db: Session = Depends(get_db)):
    st = db.query(models.Student).filter(models.Student.id == stu_id).first()
    if not st: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump().items(): setattr(st, k, v)
    db.commit(); db.refresh(st)
    return st

@app.delete("/api/v1/students/{stu_id}")
def delete_student(stu_id: str, db: Session = Depends(get_db)):
    db.query(models.Student).filter(models.Student.id == stu_id).delete()
    db.commit()
    return {"ok": True}

@app.post("/api/v1/students/bulk-delete")
def bulk_delete_students(payload: schemas.BulkDeleteIn, db: Session = Depends(get_db)):
    db.query(models.Student).filter(models.Student.id.in_(payload.ids)).delete(synchronize_session=False)
    db.commit()
    return {"deleted": len(payload.ids)}

@app.post("/api/v1/students/{stu_id}/transfer")
def transfer_student(stu_id: str, payload: schemas.TransferStudentIn, db: Session = Depends(get_db)):
    st = db.query(models.Student).filter(models.Student.id == stu_id).first()
    if not st: raise HTTPException(404, "Not found")
    st.major_id = payload.major_id; st.section_id = payload.section_id; st.level_id = payload.level_id
    db.commit()
    return {"ok": True}

@app.post("/api/v1/students/{stu_id}/carryover")
def add_carryover(stu_id: str, payload: schemas.CarryoverIn, db: Session = Depends(get_db)):
    exists = db.query(models.StudentCarryover).filter_by(student_id=stu_id, course_id=payload.course_id).first()
    if not exists:
        db.add(models.StudentCarryover(student_id=stu_id, course_id=payload.course_id))
        db.commit()
    return {"ok": True}

@app.delete("/api/v1/students/{stu_id}/carryover/{course_id}")
def remove_carryover(stu_id: str, course_id: str, db: Session = Depends(get_db)):
    db.query(models.StudentCarryover).filter_by(student_id=stu_id, course_id=course_id).delete()
    db.commit()
    return {"ok": True}

@app.post("/api/v1/students/import-excel")
async def import_students_excel(file: UploadFile = File(...), db: Session = Depends(get_db)):
    wb = openpyxl.load_workbook(file.file, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return {"imported": 0}
    headers = [str(h or "").strip() for h in rows[0]]
    majors = {m.name: m for m in db.query(models.Major).all()}
    levels = {l.name: l.id for l in db.query(models.Level).all()}
    added = 0
    for row in rows[1:]:
        rec = dict(zip(headers, row))
        acad = str(rec.get("الرقم_الاكاديمي") or rec.get("academic_id") or "").strip()
        name = str(rec.get("الاسم") or rec.get("name") or "").strip()
        if not acad or not name or db.query(models.Student).filter(models.Student.academic_id == acad).first():
            continue
        m_obj = majors.get(str(rec.get("التخصص") or "").strip()) or next(iter(majors.values()), None)
        sec_id = ""
        if m_obj and m_obj.sections:
            sec_name = str(rec.get("الشعبة") or "").strip()
            sec_id = next((s.id for s in m_obj.sections if s.name == sec_name), m_obj.sections[0].id)
        db.add(models.Student(
            id=new_id("st"), academic_id=acad, name=name,
            major_id=m_obj.id if m_obj else "", section_id=sec_id,
            level_id=levels.get(str(rec.get("المستوى") or "").strip(), next(iter(levels.values()), ""))
        ))
        added += 1
    db.commit()
    return {"imported": added}

# -------------------- LECTURES, UPLOADS, LIVE & TRACKING --------------------
@app.get("/api/v1/lectures")
def list_lectures(db: Session = Depends(get_db)):
    lecs = db.query(models.Lecture).all()
    return [{
        "id": l.id, "course_id": l.course_id, "instructor_id": l.instructor_id,
        "title": l.title, "description": l.description, "status": l.status,
        "is_live_now": l.is_live_now, "video_duration_sec": l.video_duration_sec,
        "created_at": l.created_at,
        "contents": [{"id": c.id, "type": c.type, "name": c.name, "size": c.size, "url": c.url} for c in l.contents]
    } for l in lecs]

@app.post("/api/v1/lectures")
def create_lecture(payload: schemas.LectureIn, db: Session = Depends(get_db)):
    lec = models.Lecture(id=new_id("lec"), **payload.model_dump())
    db.add(lec); db.commit(); db.refresh(lec)
    return lec

@app.put("/api/v1/lectures/{lec_id}")
def update_lecture(lec_id: str, payload: schemas.LectureIn, db: Session = Depends(get_db)):
    lec = db.query(models.Lecture).filter(models.Lecture.id == lec_id).first()
    if not lec: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump().items(): setattr(lec, k, v)
    db.commit(); db.refresh(lec)
    return lec

@app.delete("/api/v1/lectures/{lec_id}")
def delete_lecture(lec_id: str, db: Session = Depends(get_db)):
    lec = db.query(models.Lecture).filter(models.Lecture.id == lec_id).first()
    if lec: db.delete(lec); db.commit()
    return {"ok": True}

@app.post("/api/v1/lectures/{lec_id}/publish")
def publish_lecture(lec_id: str, db: Session = Depends(get_db)):
    lec = db.query(models.Lecture).filter(models.Lecture.id == lec_id).first()
    if not lec: raise HTTPException(404, "Not found")
    lec.status = "published"; db.commit()
    return {"status": "published"}

@app.post("/api/v1/lectures/{lec_id}/unpublish")
def unpublish_lecture(lec_id: str, db: Session = Depends(get_db)):
    lec = db.query(models.Lecture).filter(models.Lecture.id == lec_id).first()
    if not lec: raise HTTPException(404, "Not found")
    lec.status = "draft"; db.commit()
    return {"status": "draft"}

@app.post("/api/v1/lectures/{lec_id}/live")
def toggle_live(lec_id: str, active: bool = True, db: Session = Depends(get_db)):
    lec = db.query(models.Lecture).filter(models.Lecture.id == lec_id).first()
    if not lec: raise HTTPException(404, "Not found")
    lec.is_live_now = active; db.commit()
    return {"is_live_now": active}

@app.post("/api/v1/lectures/{lec_id}/upload")
async def upload_lecture_content(
    lec_id: str,
    content_type: str = Form("file"),
    display_name: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    safe_name = f"{uuid.uuid4().hex[:8]}_{file.filename}"
    dest_path = os.path.join(UPLOAD_DIR, safe_name)
    with open(dest_path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    size_mb = round(os.path.getsize(dest_path) / (1024 * 1024), 2)
    cnt = models.LectureContent(
        id=new_id("cnt"), lecture_id=lec_id, type=content_type,
        name=display_name or file.filename, size=f"{size_mb} MB", url=f"/uploads/{safe_name}"
    )
    db.add(cnt); db.commit(); db.refresh(cnt)
    return cnt

@app.get("/api/v1/lectures/{lec_id}/tracking")
def get_lecture_tracking(lec_id: str, db: Session = Depends(get_db)):
    rows = db.query(models.LectureTracking).filter(models.LectureTracking.lecture_id == lec_id).all()
    return [{
        "student_id": r.student_id, "attended_live": r.attended_live,
        "watched_video": r.watched_video, "watch_seconds": r.watch_seconds,
        "viewed_content_ids": json.loads(r.viewed_content_ids or "[]"), "last_active": r.last_active
    } for r in rows]

@app.post("/api/v1/lectures/{lec_id}/tracking")
def update_lecture_tracking(lec_id: str, payload: schemas.TrackingUpdateIn, db: Session = Depends(get_db)):
    row = db.query(models.LectureTracking).filter_by(lecture_id=lec_id, student_id=payload.student_id).first()
    if not row:
        row = models.LectureTracking(lecture_id=lec_id, student_id=payload.student_id)
        db.add(row)
    if payload.attended_live is not None: row.attended_live = payload.attended_live
    if payload.watched_video is not None: row.watched_video = payload.watched_video
    row.watch_seconds = (row.watch_seconds or 0) + payload.watch_seconds_delta
    if payload.viewed_content_id:
        ids = json.loads(row.viewed_content_ids or "[]")
        if payload.viewed_content_id not in ids: ids.append(payload.viewed_content_id)
        row.viewed_content_ids = json.dumps(ids)
    row.last_active = datetime.now().strftime("%Y-%m-%d %H:%M")
    db.commit()
    return {"ok": True}

# -------------------- ASSIGNMENTS --------------------
@app.get("/api/v1/assignments")
def list_assignments(db: Session = Depends(get_db)):
    return db.query(models.Assignment).all()

@app.post("/api/v1/assignments")
def create_assignment(payload: schemas.AssignmentIn, db: Session = Depends(get_db)):
    asg = models.Assignment(id=new_id("asg"), **payload.model_dump())
    db.add(asg); db.commit(); db.refresh(asg)
    return asg

@app.put("/api/v1/assignments/{asg_id}")
def update_assignment(asg_id: str, payload: schemas.AssignmentIn, db: Session = Depends(get_db)):
    asg = db.query(models.Assignment).filter(models.Assignment.id == asg_id).first()
    if not asg: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump().items(): setattr(asg, k, v)
    db.commit(); db.refresh(asg)
    return asg

@app.delete("/api/v1/assignments/{asg_id}")
def delete_assignment(asg_id: str, db: Session = Depends(get_db)):
    db.query(models.Assignment).filter(models.Assignment.id == asg_id).delete()
    db.commit()
    return {"ok": True}

@app.post("/api/v1/assignments/{asg_id}/submit")
async def submit_assignment(
    asg_id: str,
    student_id: str = Form(...),
    text: str = Form(""),
    file: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    file_name, file_url = "", ""
    if file and file.filename:
        safe_name = f"{uuid.uuid4().hex[:8]}_{file.filename}"
        dest = os.path.join(UPLOAD_DIR, safe_name)
        with open(dest, "wb") as out:
            shutil.copyfileobj(file.file, out)
        file_name = file.filename
        file_url = f"/uploads/{safe_name}"

    sub = db.query(models.AssignmentSubmission).filter_by(assignment_id=asg_id, student_id=student_id).first()
    if not sub:
        sub = models.AssignmentSubmission(assignment_id=asg_id, student_id=student_id)
        db.add(sub)
    sub.text = text
    if file_name:
        sub.file_name = file_name; sub.file_url = file_url
    sub.submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    db.commit()
    return {"ok": True}

@app.post("/api/v1/assignments/{asg_id}/grade/{student_id}")
def grade_assignment(asg_id: str, student_id: str, payload: schemas.GradeIn, db: Session = Depends(get_db)):
    sub = db.query(models.AssignmentSubmission).filter_by(assignment_id=asg_id, student_id=student_id).first()
    if not sub: raise HTTPException(404, "لا يوجد تسليم لهذا الطالب")
    sub.grade = payload.grade; sub.feedback = payload.feedback
    db.commit()
    return {"ok": True}

# -------------------- USERS & PERMISSIONS --------------------
@app.get("/api/v1/users")
def list_users(db: Session = Depends(get_db)):
    return db.query(models.User).all()

@app.post("/api/v1/users")
def create_user(payload: schemas.UserIn, db: Session = Depends(get_db)):
    u = models.User(id=new_id("u"), **payload.model_dump())
    db.add(u); db.commit(); db.refresh(u)
    return u

@app.put("/api/v1/users/{user_id}")
def update_user(user_id: str, payload: schemas.UserIn, db: Session = Depends(get_db)):
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump().items(): setattr(u, k, v)
    db.commit(); db.refresh(u)
    return u

@app.get("/api/v1/permissions")
def get_permissions(db: Session = Depends(get_db)):
    rows = db.query(models.RolePermission).all()
    return {r.role: json.loads(r.permissions_json) for r in rows}

@app.put("/api/v1/permissions/{role}")
def update_permissions(role: str, payload: schemas.PermissionUpdateIn, db: Session = Depends(get_db)):
    row = db.query(models.RolePermission).filter(models.RolePermission.role == role).first()
    if not row:
        row = models.RolePermission(role=role, permissions_json=json.dumps(payload.permissions))
        db.add(row)
    else:
        row.permissions_json = json.dumps(payload.permissions)
    db.commit()
    return {"ok": True}

# -------------------- REAL-TIME WEBSOCKET FOR LIVE BROADCAST --------------------
live_rooms: Dict[str, List[WebSocket]] = {}

@app.websocket("/ws/live/{lecture_id}")
async def live_ws(websocket: WebSocket, lecture_id: str):
    await websocket.accept()
    live_rooms.setdefault(lecture_id, []).append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            for conn in list(live_rooms.get(lecture_id, [])):
                if conn != websocket:
                    await conn.send_text(data)
    except WebSocketDisconnect:
        if websocket in live_rooms.get(lecture_id, []):
            live_rooms[lecture_id].remove(websocket)
