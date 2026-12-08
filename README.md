# منصة آفاق التعليمية - FastAPI Backend

مشروع FastAPI متكامل وجاهز للتشغيل المحلي أو الاستضافة السحابية (Render / Railway / VPS) مع قاعدة بيانات SQLite (أو PostgreSQL عبر متغير `DATABASE_URL`).

## التشغيل المحلي
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- واجهة المنصة: `http://localhost:8000/`
- توثيق الـ API التفاعلي (Swagger): `http://localhost:8000/docs`
