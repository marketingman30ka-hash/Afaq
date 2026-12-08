import json
from sqlalchemy.orm import Session
import models

DEFAULT_PERMS = {
    "admin":      {"academic": True, "schedules": True, "students": True, "users": True, "lectures_manage": False, "live_stream": False, "monitoring": True},
    "head":       {"academic": True, "schedules": True, "students": True, "users": False, "lectures_manage": False, "live_stream": False, "monitoring": True},
    "supervisor": {"academic": False, "schedules": True, "students": False, "users": False, "lectures_manage": False, "live_stream": False, "monitoring": True},
    "instructor": {"academic": False, "schedules": False, "students": False, "users": False, "lectures_manage": True, "live_stream": True, "monitoring": False},
    "student":    {"academic": False, "schedules": False, "students": False, "users": False, "lectures_manage": False, "live_stream": False, "monitoring": False},
}

def seed_if_empty(db: Session):
    if db.query(models.User).first():
        return

    db.add_all([
        models.AcademicYear(id="y1", name="2025 / 2026", is_active=False),
        models.AcademicYear(id="y2", name="2026 / 2027", is_active=True),
        models.Level(id="lvl1", name="المستوى الأول", order=1),
        models.Level(id="lvl2", name="المستوى الثاني", order=2),
        models.Level(id="lvl3", name="المستوى الثالث", order=3),
        models.Level(id="lvl4", name="المستوى الرابع", order=4),
    ])
    db.flush()

    db.add_all([
        models.Semester(id="s1", name="الفصل الأول", year_id="y2", is_active=True),
        models.Semester(id="s2", name="الفصل الثاني", year_id="y2", is_active=False),
    ])
    db.flush()

    m1 = models.Major(id="m1", name="نظم المعلومات الإدارية", code="MIS", has_sections=True)
    m2 = models.Major(id="m2", name="المحاسبة", code="ACC", has_sections=True)
    m3 = models.Major(id="m3", name="إدارة الأعمال", code="BUS", has_sections=False)
    db.add_all([m1, m2, m3])
    db.flush()

    db.add_all([
        models.Section(id="sec1", name="شعبة أ (صباحي)", major_id="m1"),
        models.Section(id="sec2", name="شعبة ب (مسائي)", major_id="m1"),
        models.Section(id="sec3", name="شعبة 1", major_id="m2"),
        models.Section(id="sec4", name="شعبة 2", major_id="m2"),
    ])
    db.flush()

    db.add_all([
        models.Course(id="c1", code="MIS201", name="تحليل وتصميم النظم", major_id="m1", level_id="lvl2", semester_id="s1", credits=3),
        models.Course(id="c2", code="ACC202", name="محاسبة التكاليف", major_id="m2", level_id="lvl2", semester_id="s1", credits=3),
        models.Course(id="c3", code="BUS301", name="إدارة المشاريع", major_id="m3", level_id="lvl3", semester_id="s1", credits=3),
    ])
    db.flush()

    db.add_all([
        models.User(id="u1", name="م. طارق السالم", username="admin", password="123", role="admin"),
        models.User(id="u2", name="د. خالد الحمادي", username="head", password="123", role="head"),
        models.User(id="u3", name="أ. سارة العتيبي", username="supervisor", password="123", role="supervisor"),
        models.User(id="u4", name="د. أحمد المنصور", username="ahmed", password="123", role="instructor", specialty="نظم المعلومات"),
    ])

    db.add_all([
        models.Student(id="st1", academic_id="20241001", name="عمر محمد القحطاني", major_id="m1", section_id="sec1", level_id="lvl2"),
        models.Student(id="st2", academic_id="20241002", name="فاطمة علي الحربي", major_id="m1", section_id="sec1", level_id="lvl2"),
    ])

    for role, perms in DEFAULT_PERMS.items():
        db.add(models.RolePermission(role=role, permissions_json=json.dumps(perms)))

    db.commit()
