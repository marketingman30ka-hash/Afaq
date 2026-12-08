from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class LoginRequest(BaseModel):
    username: str
    password: str

class SimpleItemIn(BaseModel):
    name: str
    is_active: Optional[bool] = False
    year_id: Optional[str] = None
    order: Optional[int] = 1

class MajorIn(BaseModel):
    name: str
    code: str
    has_sections: bool = False
    sections: Optional[List[str]] = []

class SectionIn(BaseModel):
    name: str

class CourseIn(BaseModel):
    code: str
    name: str
    major_id: str
    level_id: str
    semester_id: str
    credits: int = 3

class UserIn(BaseModel):
    name: str
    username: str
    password: str = "123"
    role: str
    email: str = ""
    specialty: str = ""
    active: bool = True

class StudentIn(BaseModel):
    academic_id: str
    name: str
    major_id: str
    section_id: str = ""
    level_id: str
    active: bool = True

class BulkDeleteIn(BaseModel):
    ids: List[str]

class TransferStudentIn(BaseModel):
    major_id: str
    section_id: str = ""
    level_id: str

class CarryoverIn(BaseModel):
    course_id: str

class ScheduleTargetIn(BaseModel):
    major_id: str
    section_id: str = ""
    level_id: str

class ScheduleIn(BaseModel):
    course_id: str
    instructor_id: str
    day: str
    time: str
    room: str = ""
    targets: List[ScheduleTargetIn]

class LectureIn(BaseModel):
    course_id: str
    instructor_id: str
    title: str
    description: str = ""
    status: str = "draft"
    video_duration_sec: int = 1200

class TrackingUpdateIn(BaseModel):
    student_id: str
    attended_live: Optional[bool] = None
    watched_video: Optional[bool] = None
    watch_seconds_delta: int = 0
    viewed_content_id: Optional[str] = None

class AssignmentIn(BaseModel):
    course_id: str
    instructor_id: str
    title: str
    description: str = ""
    due_date: str
    max_grade: int = 20

class GradeIn(BaseModel):
    grade: int
    feedback: str = ""

class PermissionUpdateIn(BaseModel):
    permissions: Dict[str, Any]
