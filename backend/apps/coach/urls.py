# apps/coach/urls.py
from django.urls import path
from .views import (
    coach_ask_view,
    list_conversations_view,
    create_conversation_view,
    conversation_messages_view,
    delete_conversation_view
)
from .stream import stream_coach_answer

urlpatterns = [
    path("ask/", coach_ask_view, name="coach-ask"),
    path("stream/", stream_coach_answer, name="coach-stream"),
    path("conversations/", list_conversations_view, name="coach-convos"),
    path("conversations/create/", create_conversation_view, name="coach-convos-create"),
    path("conversations/<int:convo_id>/messages/", conversation_messages_view, name="coach-convo-messages"),
    path("conversations/<int:convo_id>/", delete_conversation_view, name="coach-convo-delete"),
]
