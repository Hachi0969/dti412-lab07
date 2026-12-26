# DTI412 Lab 07: Complete CRUD API with DRF ModelViewSet and Routers

Smart Internship Management System, built on the Lab 06 project.

## Run

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

Create a `.env` file next to `manage.py`:

```
SECRET_KEY=change-me
DEBUG=True
```

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

In `/admin/`, create the groups `Student` and `Lecturer` and add users to them.

## Endpoints

| URL | Methods |
| --- | --- |
| `/api/v1/` | GET (API root) |
| `/api/v1/students/` | GET, POST |
| `/api/v1/students/{id}/` | GET, PUT, PATCH, DELETE |
| `/api/v1/requests/` | GET, POST |
| `/api/v1/requests/{id}/` | GET, PUT, PATCH, DELETE |
| `/api/v1/requests/{id}/approve/` | POST (lecturer or staff) |
| `/api/v1/requests/{id}/reject/` | POST (lecturer or staff) |

Filtering and search: `/api/v1/requests/?status=APPROVED`, `/api/v1/requests/?search=TechCorp`

## Rules

- GPA must be at least 2.00.
- `end_date` must be strictly after `start_date` (checked on POST, PUT and PATCH).
- Reading needs a login. Students write only their own records; staff can write any record.
- A request takes either `student` (profile id) or a nested `student_detail` object:

```json
{
  "student_detail": {"student_id": "STD0000002", "gpa": "3.40", "major": "Computer Science"},
  "company_name": "TechCorp",
  "position": "Backend Intern",
  "start_date": "2027-06-01",
  "end_date": "2027-08-31"
}
```

## Test

```bash
python manage.py test internships
```

The Postman collection is in `postman/`.
