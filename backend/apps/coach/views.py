# apps/coach/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from django.utils.text import Truncator
from .models import ChatLog, Conversation
from .services import ask_coach, CoachAnswer

def _title_from(question: str) -> str:
    return Truncator(question.strip().replace("\n", " ")).chars(60)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_conversations_view(request):
    convos = Conversation.objects.filter(user=request.user).order_by("-updated_at")
    data = [{"id": c.id, "title": c.title, "updated_at": c.updated_at.isoformat()} for c in convos]
    return Response({"conversations": data})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_conversation_view(request):
    title = (request.data.get("title") or "").strip() or "New chat"
    c = Conversation.objects.create(user=request.user, title=title)
    return Response({"id": c.id, "title": c.title, "created_at": c.created_at.isoformat()})

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_conversation_view(request, convo_id: int):
    try:
        convo = Conversation.objects.get(id=convo_id, user=request.user)
    except Conversation.DoesNotExist:
        return Response({"error": "Not found"}, status=404)

    convo.delete()  # ChatLog has FK with on_delete=CASCADE, so messages go too
    return Response(status=204)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def conversation_messages_view(request, convo_id: int):
    try:
        c = Conversation.objects.get(id=convo_id, user=request.user)
    except Conversation.DoesNotExist:
        return Response({"error": "Not found"}, status=404)

    logs = c.logs.order_by("created_at")
    # flatten into chat-like list
    msgs = []
    for l in logs:
        msgs.append({"role": "user", "text": l.question, "created_at": l.created_at.isoformat()})
        msgs.append({"role": "coach", "text": l.response, "category": l.category, "created_at": l.created_at.isoformat()})
    return Response({"messages": msgs, "title": c.title})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def coach_ask_view(request):
    question = (request.data.get("question") or "").strip()
    convo_id = request.data.get("conversation_id")
    if not question:
        return Response({"error": "question is required"}, status=400)

    # find or create convo
    if convo_id:
        try:
            convo = Conversation.objects.get(id=convo_id, user=request.user)
        except Conversation.DoesNotExist:
            return Response({"error": "conversation not found"}, status=404)
    else:
        convo = Conversation.objects.create(user=request.user, title="New chat")

    # If first message & placeholder title -> rename to prompt excerpt
    if not convo.logs.exists() and (not convo.title or convo.title.strip().lower() in {"new chat", "untitled"}):
        new_title = _title_from(question)
        Conversation.objects.filter(id=convo.id).update(title=new_title, updated_at=timezone.now())
        convo.title = new_title  # keep local in sync
    else:
        new_title = convo.title

    # short history for context
    prev = list(convo.logs.order_by("-created_at")[:6])
    history = [(l.question, l.response) for l in reversed(prev)]

    result = ask_coach(question, history=history)

    ChatLog.objects.create(
        user=request.user,
        conversation=convo,
        question=question,
        response=result.answer,
        category=result.category,
        created_at=timezone.now(),
    )
    Conversation.objects.filter(id=convo.id).update(updated_at=timezone.now())

    return Response({
        "conversation_id": convo.id,
        "conversation_title": new_title,   # <-- return the (possibly updated) title
        "answer": result.answer,
        "drills": result.drills,
        "category": result.category,
        "caution": result.caution,
    })