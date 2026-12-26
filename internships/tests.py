from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import InternshipRequest, StudentProfile

REQUESTS = '/api/v1/requests/'
STUDENTS = '/api/v1/students/'


class InternshipApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        students = Group.objects.create(name='Student')
        lecturers = Group.objects.create(name='Lecturer')
        self.alice, self.bob, self.carol, self.lecturer = (
            User.objects.create_user(n, password='x') for n in ('alice', 'bob', 'carol', 'lect'))
        for user in (self.alice, self.bob, self.carol):
            user.groups.add(students)
        self.lecturer.groups.add(lecturers)
        self.a = StudentProfile.objects.create(user=self.alice, student_id='S1', gpa=3, major='IT')
        self.b = StudentProfile.objects.create(user=self.bob, student_id='S2', gpa=3, major='IT')
        self.req = InternshipRequest.objects.create(
            student=self.a, company_name='TechCorp', position='Dev',
            start_date='2027-01-01', end_date='2027-03-01')
        self.client.force_authenticate(self.alice)

    def payload(self, **extra):
        data = {'student': self.a.id, 'company_name': 'Acme', 'position': 'QA',
                'start_date': '2027-06-01', 'end_date': '2027-08-01'}
        data.update(extra)
        return {k: v for k, v in data.items() if v is not None}

    def detail(self):
        return f'{REQUESTS}{self.req.id}/'

    def test_full_crud(self):
        created = self.client.post(REQUESTS, self.payload(), format='json')
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['student_detail']['student_id'], 'S1')
        url = f"{REQUESTS}{created.data['id']}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.put(url, self.payload(position='Ops'), format='json').status_code, 200)
        self.assertEqual(self.client.patch(url, {'position': 'PM'}, format='json').status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_date_validation_on_post_and_patch(self):
        bad = self.client.post(REQUESTS, self.payload(end_date='2027-06-01'), format='json')
        self.assertEqual(bad.status_code, 400)
        self.assertIn('end_date', bad.data)
        bad = self.client.patch(self.detail(), {'end_date': '2026-01-01'}, format='json')
        self.assertEqual(bad.status_code, 400)

    def test_low_gpa_rejected(self):
        res = self.client.patch(f'{STUDENTS}{self.a.id}/', {'gpa': '1.99'}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_approve_and_reject_are_for_reviewers(self):
        self.assertEqual(self.client.post(self.detail() + 'approve/').status_code, 403)
        self.client.force_authenticate(self.lecturer)
        res = self.client.post(self.detail() + 'approve/')
        self.assertEqual((res.status_code, res.data['data']['status']), (200, 'APPROVED'))
        res = self.client.post(self.detail() + 'reject/')
        self.assertEqual(res.data['data']['status'], 'REJECTED')

    def test_nested_create_and_update(self):
        self.client.force_authenticate(self.carol)
        detail = {'student_id': 'S3', 'gpa': '3.50', 'major': 'CS'}
        res = self.client.post(REQUESTS, self.payload(student=None, student_detail=detail), format='json')
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(StudentProfile.objects.get(user=self.carol).student_id, 'S3')
        res = self.client.patch(f"{REQUESTS}{res.data['id']}/",
                                {'student_detail': {'student_id': 'S3', 'major': 'AI'}}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(StudentProfile.objects.get(user=self.carol).major, 'AI')

    def test_nested_cannot_create_for_someone_else(self):
        detail = {'user': self.carol.id, 'student_id': 'S9', 'gpa': '3.00', 'major': 'CS'}
        res = self.client.post(REQUESTS, self.payload(student=None, student_detail=detail), format='json')
        self.assertEqual(res.status_code, 403)
        self.assertFalse(StudentProfile.objects.filter(student_id='S9').exists())

    def test_create_profile(self):
        self.client.force_authenticate(self.carol)
        body = {'student_id': 'S3', 'gpa': '3.00', 'major': 'CS'}
        self.assertEqual(self.client.post(STUDENTS, body, format='json').status_code, 201)
        body['student_id'] = 'S4'
        self.assertEqual(self.client.post(STUDENTS, body, format='json').status_code, 400)

    def test_filter_and_search(self):
        self.assertEqual(len(self.client.get(REQUESTS + '?status=APPROVED').data), 0)
        self.assertEqual(len(self.client.get(REQUESTS + '?status=PENDING').data), 1)
        self.assertEqual(len(self.client.get(REQUESTS + '?search=techcorp').data), 1)
        self.assertEqual(len(self.client.get(REQUESTS + '?search=nothing').data), 0)

    def test_permissions(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get(self.detail()).status_code, 200)
        self.assertEqual(self.client.patch(self.detail(), {'position': 'x'}).status_code, 403)
        self.assertEqual(self.client.delete(self.detail()).status_code, 403)
        self.assertEqual(self.client.post(REQUESTS, self.payload(), format='json').status_code, 403)
        self.client.force_authenticate(self.lecturer)
        self.assertEqual(self.client.get(REQUESTS).status_code, 200)
        self.assertEqual(self.client.post(REQUESTS, self.payload(), format='json').status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.get(REQUESTS).status_code, (401, 403))
