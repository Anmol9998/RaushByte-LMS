from django.urls import re_path
from .views import PlaceholderView

urlpatterns = [
    re_path(r"^$", PlaceholderView.as_view(), name="placeholder"),
]
