from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import StudentProfile, InternshipRequest
from .permissions import IsReviewer, IsStudentOrReadOnly
from .serializers import StudentProfileSerializer, InternshipRequestSerializer


def check_owner(request, user):
    """Object permissions do not run on create, so ownership of the payload is checked here."""
    if user is not None and user != request.user and not request.user.is_staff:
        raise PermissionDenied("Students can only create or edit their own records.")


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user').order_by('id')
    serializer_class = StudentProfileSerializer
    permission_classes = [IsStudentOrReadOnly]

    def perform_create(self, serializer):
        check_owner(self.request, serializer.validated_data['user'])
        serializer.save()


class InternshipRequestViewSet(viewsets.ModelViewSet):
    queryset = InternshipRequest.objects.select_related('student__user').order_by('id')
    serializer_class = InternshipRequestSerializer
    permission_classes = [IsStudentOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['status']          # ?status=APPROVED
    search_fields = ['company_name']       # ?search=TechCorp

    def perform_create(self, serializer):
        self._check_student(serializer)
        serializer.save()

    def perform_update(self, serializer):
        self._check_student(serializer)
        serializer.save()

    def _check_student(self, serializer):
        student = serializer.validated_data.get('student')
        if isinstance(student, dict):      # nested payload
            check_owner(self.request, student.get('user'))
        elif student is not None:          # profile id
            check_owner(self.request, student.user)

    @action(detail=True, methods=['post'], url_path='approve',
            permission_classes=[IsAuthenticated, IsReviewer])
    def approve_request(self, request, pk=None):
        return self._set_status('APPROVED', "Internship request successfully approved.")

    @action(detail=True, methods=['post'], url_path='reject',
            permission_classes=[IsAuthenticated, IsReviewer])
    def reject_request(self, request, pk=None):
        return self._set_status('REJECTED', "Internship request rejected.")

    def _set_status(self, new_status, message):
        internship_req = self.get_object()
        internship_req.status = new_status
        internship_req.save(update_fields=['status'])
        serializer = self.get_serializer(internship_req)
        return Response({"message": message, "data": serializer.data}, status=status.HTTP_200_OK)
