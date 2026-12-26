from django.urls import path
from .views import InternshipRequestViewSet

# Temporary manual mapping; replaced by DefaultRouter in Part 4.
urlpatterns = [
    path('api/v1/requests/', InternshipRequestViewSet.as_view({'get': 'list', 'post': 'create'})),
]
