import json
from datetime import datetime

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from database import db
from services.learning_agent import LearningAgent
from services.pdf_processor import extract_pdf


# One server-side agent instance keeps the graph and Gemini client available
# to Django views. The templates and URLs remain unchanged.
learning_agent = LearningAgent()


def _student(request):
    name = request.session.get("student_name", "Student")
    return name, db.get_or_create_student(name)


def _context(request):
    name, student_id = _student(request)
    docs = db.documents(student_id)
    attempts, topic_scores = db.analytics(student_id)
    study_plan, recommendation = learning_agent.create_study_plan(topic_scores)
    return {"student_name": name, "student_id": student_id, "docs": docs, "topics": db.document_topics(student_id), "attempts": attempts, "topic_scores": topic_scores, "metrics": db.dashboard(student_id), "next_session": recommendation, "study_plan": study_plan, "ai_ready": learning_agent.ready}


def dashboard(request):
    context = _context(request)
    context["recent_activity"] = context["docs"][:4]
    context["plan_items"] = context["study_plan"][:3]
    return render(request, "dashboard.html", context)



def upload_pdf(request):

    _, student_id = _student(request)

    # GET request → show upload page
    if request.method == "GET":
        return render(request, "upload.html", _context(request))

    # POST request → process uploaded PDF
    if not learning_agent.ready:
        messages.error(
            request,
            "AI service is not configured yet. Add GEMINI_API_KEY to the project's .env file, then restart the server."
        )
        return redirect("upload")

    file = request.FILES.get("pdf")

    if not file or not file.name.lower().endswith(".pdf"):
        messages.error(request, "Please choose a valid PDF file.")
        return redirect("upload")

    try:
        text, pages = extract_pdf(file)
        analysis = learning_agent.analyze_material(text)

        found_topics = analysis.get("topics") or [
            {
                "name": "General material",
                "description": "Material overview"
            }
        ]

        db.save_document(
            student_id,
            file.name,
            pages,
            text,
            analysis,
            found_topics
        )

        db.log_session(
            student_id,
            "Document",
            f"Processed {file.name}"
        )

        messages.success(
            request,
            f"{file.name} was analyzed successfully."
        )

        return redirect("material")
    except Exception as e:
     print("PDF PROCESSING ERROR:", repr(e))
     messages.error(request, f"PDF error: {e}")
     return redirect("upload")

def study_material(request):
    context = _context(request)
    selected_id = request.GET.get("document")
    selected = next((d for d in context["docs"] if str(d["id"]) == selected_id), context["docs"][0] if context["docs"] else None)
    context["selected"] = selected
    context["analysis"] = json.loads(selected["summary_json"] or "{}") if selected else {}
    return render(request, "study_material.html", context)


def tutor(request):
    context = _context(request)
    context["chat"] = request.session.get("chat", [])
    return render(request, "tutor.html", context)



def tutor_api(request):
    _, student_id = _student(request)
    question = (request.POST.get("question") or "").strip()
    if not question:
        return JsonResponse({"error": "Please enter a question."}, status=400)
    history = request.session.get("chat", [])
    try:
        answer = learning_agent.answer_tutor(db.material(student_id), history, question)
        history.extend([{"role": "user", "content": question, "time": datetime.now().strftime("%H:%M")}, {"role": "assistant", "content": answer, "time": datetime.now().strftime("%H:%M")}])
        request.session["chat"] = history[-20:]
        db.log_session(student_id, "Tutor", "Asked tutor")
        return JsonResponse({"answer": answer, "time": datetime.now().strftime("%H:%M")})
    except Exception:
        return JsonResponse({"error": "The tutor is temporarily unavailable. Please check your material and Gemini configuration."}, status=503)


def questions(request):
    context = _context(request)
    if request.method == "POST":
        _, student_id = _student(request)
        topic = request.POST.get("topic", "General material")
        difficulty = request.POST.get("difficulty", "Medium")
        kind = request.POST.get("kind", "MCQ")
        count = min(max(int(request.POST.get("count", 5)), 1), 15)
        try:
            generated = learning_agent.generate_questions(db.material(student_id), topic, difficulty, kind, count)
            db.save_questions(student_id, generated)
            context["generated"] = generated
            db.log_session(student_id, topic, "Generated practice")
            messages.success(request, f"Created {len(generated)} practice questions.")
        except Exception:
            messages.error(request, "Question generation failed. Please confirm Gemini is configured and try again.")
    return render(request, "questions.html", context)


def test(request):
    context = _context(request)
    _, student_id = _student(request)
    if request.method == "POST" and request.POST.get("action") == "start":
        topic, difficulty = request.POST.get("topic"), request.POST.get("difficulty")
        count = min(max(int(request.POST.get("count", 5)), 1), 15)
        questions = db.recent_questions(student_id, topic, difficulty, count)
        if len(questions) < count:
            try:
                db.save_questions(student_id, learning_agent.generate_questions(db.material(student_id), topic, difficulty, "MCQ", count))
                questions = db.recent_questions(student_id, topic, difficulty, count)
            except Exception:
                messages.error(request, "Unable to prepare the test right now.")
        request.session["test"] = {"topic": topic, "difficulty": difficulty, "questions": questions}
        return redirect("test")
    active = request.session.get("test")
    if request.method == "POST" and request.POST.get("action") == "submit" and active:
        answers = []
        for question in active["questions"]:
            selected = request.POST.get(f"q_{question['id']}", "")
            answers.append({"id": question["id"], "topic": question["topic"], "selected": selected, "correct": selected.strip().lower() == question["correct_answer"].strip().lower()})
        db.save_attempt(student_id, active["topic"], active["difficulty"], answers)
        request.session.pop("test", None)
        score = round(100 * sum(a["correct"] for a in answers) / len(answers), 1) if answers else 0
        correct = sum(a["correct"] for a in answers)
        return render(request, "test_result.html", {**context, "score": score, "correct": correct, "wrong": len(answers) - correct, "total": len(answers), "topic": active["topic"]})
    context["active_test"] = active
    return render(request, "test.html", context)


def performance(request):
    context = _context(request)
    context["insight"] = learning_agent.analyze_performance(context["attempts"], context["topic_scores"])
    return render(request, "performance.html", context)


def study_plan(request):
    context = _context(request)
    context["plan_items"] = context["study_plan"]
    context["completed"] = request.session.get("completed_tasks", [])
    return render(request, "study_plan.html", context)


@require_POST
def plan_toggle(request):
    task = request.POST.get("task", "")
    completed = request.session.get("completed_tasks", [])
    if task in completed: completed.remove(task)
    else: completed.append(task)
    request.session["completed_tasks"] = completed
    return JsonResponse({"completed": task in completed, "count": len(completed)})


def settings_view(request):
    context = _context(request)
    if request.method == "POST":
        name = request.POST.get("student_name", "").strip()
        if 1 <= len(name) <= 60:
            request.session["student_name"] = name
            messages.success(request, "Your profile preferences were saved.")
            return redirect("settings")
        messages.error(request, "Enter a name between 1 and 60 characters.")
    return render(request, "settings.html", context)
