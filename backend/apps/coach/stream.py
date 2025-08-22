from django.http import StreamingHttpResponse
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.utils.timezone import now
from openai import OpenAI
from apps.coach.models import ChatLog  

client = OpenAI(api_key=settings.OPENAI_API_KEY)

@csrf_exempt
@require_GET
def stream_coach_answer(request):
    question = (request.GET.get("q") or "").strip()
    if not question:
        return StreamingHttpResponse(
            "event: error\ndata: question required\n\n",
            content_type="text/event-stream"
        )

    def event_stream():
        yield "event: start\ndata: {}\n\n"
        stream = client.chat.completions.create(
            model=settings.OPENAI_COACH_MODEL,
            temperature=0.4,
            messages=[
                {"role": "system", "content": "You are FightIQ Coach. Be concise and specific to Muay Thai."},
                {"role": "user", "content": question},
            ],
            stream=True,
        )
        chunks = []
        for chunk in stream:
            delta = getattr(chunk.choices[0].delta, "content", None) or ""
            if delta:
                chunks.append(delta)
                yield f"data: {delta}\n\n"

        answer = "".join(chunks)
        ChatLog.objects.create(
            user=getattr(request, "user", None) if getattr(request, "user", None) and request.user.is_authenticated else None,
            question=question,
            response=answer,
            category="other",
            created_at=now(),
        )
        yield "event: end\ndata: {}\n\n"

    resp = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    resp["Cache-Control"] = "no-cache"
    resp["X-Accel-Buffering"] = "no"  # for nginx buffering
    return resp
