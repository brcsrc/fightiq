from rest_framework import permissions, generics
from django.utils.dateparse import parse_date
from .models import DailyCheckIn
from .serializers import DailyCheckInSerializer

class IsOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id

class CheckInListCreateView(generics.ListCreateAPIView):
    serializer_class = DailyCheckInSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = DailyCheckIn.objects.filter(user=self.request.user).order_by("-date")
        start = self.request.query_params.get("start")
        end = self.request.query_params.get("end")
        if start:
            qs = qs.filter(date__gte=parse_date(start))
        if end:
            qs = qs.filter(date__lte=parse_date(end))
        return qs

class CheckInDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DailyCheckInSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return DailyCheckIn.objects.filter(user=self.request.user)
