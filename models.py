from sqlalchemy import Column, String, Integer, Boolean, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class AcademicYear(Base):
    __tablename__ = "academic_years"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=False)

class Semester(Base):
    __tablename__ = "semesters"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    year_id = Column(String, ForeignKey("academic_years.id"), nullable=True)
    is_active = Column(Boolean, default=False)

class Level(Base):
    __tablename__ = "levels"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    order = Column(Integer, default=1)

class Major(Base):
    __tablename__ = "majors"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    code = Column(String, nullable=False)
    has_sections = Column(Boolean, default=False)
    sections = relationship("Section", back_populates="major", cascade="all, delete-orphan")

class Section(Base):
    __tablename__ = "sections"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    major_id = Column(String, ForeignKey("majors.id"), nullable=False)
    major = relationship("Major", back_populates="sections")

class Course(Base):
    __tablename__ = "courses"
    id = Column(String, primary_key=True, index=True)
    code = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    major_id = Column(String, ForeignKey("majors.id"))
    level_id = Column(String, ForeignKey("levels.id"))
    semester_id = Column(String, ForeignKey("semesters.id"))
    credits = Column(Integer, default=3)

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    role = Column(String, nullable=False)  # admin | head | supervisor | instructor
    email = Column(String, default="")
    specialty = Column(String, default="")
    active = Column(Boolean, default=True)

class Student(Base):
    __tablename__ = "students"
    id = Column(String, primary_key=True, index=True)
    academic_id = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    major_id = Column(String, ForeignKey("majors.id"))
    section_id = Column(String, default="")
    level_id = Column(String, ForeignKey("levels.id"))
    active = Column(Boolean, default=True)

class StudentCarryover(Base):
    __tablename__ = "student_carryovers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(String, ForeignKey("students.id", ondelete="CASCADE"))
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"))

class Schedule(Base):
    __tablename__ = "schedules"
    id = Column(String, primary_key=True, index=True)
    course_id = Column(String, ForeignKey("courses.id"))
    instructor_id = Column(String, ForeignKey("users.id"))
    day = Column(String, nullable=False)
    time = Column(String, nullable=False)
    room = Column(String, default="")
    is_shared = Column(Boolean, default=False)
    targets = relationship("ScheduleTarget", back_populates="schedule", cascade="all, delete-orphan")

class ScheduleTarget(Base):
    __tablename__ = "schedule_targets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    schedule_id = Column(String, ForeignKey("schedules.id", ondelete="CASCADE"))
    major_id = Column(String, nullable=False)
    section_id = Column(String, default="")
    level_id = Column(String, nullable=False)
    schedule = relationship("Schedule", back_populates="targets")

class Lecture(Base):
    __tablename__ = "lectures"
    id = Column(String, primary_key=True, index=True)
    course_id = Column(String, ForeignKey("courses.id"))
    instructor_id = Column(String, ForeignKey("users.id"))
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    status = Column(String, default="draft")  # draft | published
    is_live_now = Column(Boolean, default=False)
    video_duration_sec = Column(Integer, default=1200)
    created_at = Column(String, default=lambda: datetime.utcnow().strftime("%Y-%m-%d"))
    contents = relationship("LectureContent", back_populates="lecture", cascade="all, delete-orphan")

class LectureContent(Base):
    __tablename__ = "lecture_contents"
    id = Column(String, primary_key=True, index=True)
    lecture_id = Column(String, ForeignKey("lectures.id", ondelete="CASCADE"))
    type = Column(String, nullable=False)  # video | image | audio | file
    name = Column(String, nullable=False)
    size = Column(String, default="")
    url = Column(String, default="")
    lecture = relationship("Lecture", back_populates="contents")

class LectureTracking(Base):
    __tablename__ = "lecture_tracking"
    id = Column(Integer, primary_key=True, autoincrement=True)
    lecture_id = Column(String, ForeignKey("lectures.id", ondelete="CASCADE"))
    student_id = Column(String, ForeignKey("students.id", ondelete="CASCADE"))
    attended_live = Column(Boolean, default=False)
    watched_video = Column(Boolean, default=False)
    watch_seconds = Column(Integer, default=0)
    viewed_content_ids = Column(Text, default="[]")
    last_active = Column(String, default="-")

class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(String, primary_key=True, index=True)
    course_id = Column(String, ForeignKey("courses.id"))
    instructor_id = Column(String, ForeignKey("users.id"))
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    due_date = Column(String, nullable=False)
    max_grade = Column(Integer, default=20)
    created_at = Column(String, default=lambda: datetime.utcnow().strftime("%Y-%m-%d"))

class AssignmentSubmission(Base):
    __tablename__ = "assignment_submissions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    assignment_id = Column(String, ForeignKey("assignments.id", ondelete="CASCADE"))
    student_id = Column(String, ForeignKey("students.id", ondelete="CASCADE"))
    text = Column(Text, default="")
    file_name = Column(String, default="")
    file_url = Column(String, default="")
    submitted_at = Column(String, default="")
    grade = Column(Integer, nullable=True)
    feedback = Column(Text, default="")

class RolePermission(Base):
    __tablename__ = "role_permissions"
    role = Column(String, primary_key=True)
    permissions_json = Column(Text, nullable=False)
