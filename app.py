import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from database import db
from services.pdf_processor import extract_pdf
from services.ai_service import AIService
from services.performance_analyzer import summary, demo_data
from services.study_planner import plan, next_session
from utils.helpers import card, require_material
from utils.validators import valid_name

st.set_page_config(page_title="StudyFlow AI", page_icon="📚", layout="wide")
st.markdown('''<style>
 .stApp {background:#f7f9fc;} .metric-card{background:white;border:1px solid #e8edf4;border-radius:14px;padding:18px;min-height:105px;box-shadow:0 3px 12px #182b4d0a}.metric-label{color:#64748b;font-size:.85rem}.metric-value{font-size:1.8rem;font-weight:700;color:#172554;margin-top:5px}.metric-note{color:#64748b;font-size:.78rem;margin-top:5px}.hero{background:linear-gradient(115deg,#172554,#2563eb);color:#fff;padding:26px 30px;border-radius:18px;margin-bottom:20px}.hero h1{margin:0;font-size:2rem}.hero p{margin:8px 0 0;color:#dbeafe}</style>''',unsafe_allow_html=True)

if "student_name" not in st.session_state: st.session_state.student_name="Student"
if "chat" not in st.session_state: st.session_state.chat=[]
if "test" not in st.session_state: st.session_state.test=None
# AIService owns the synchronous Gemini client. Keeping it in session state
# prevents Streamlit reruns from discarding a client while it is in use.
if "ai_service" not in st.session_state: st.session_state.ai_service=AIService()

with st.sidebar:
    st.title("📚 StudyFlow AI")
    name=st.text_input("Student name", value=st.session_state.student_name)
    if valid_name(name): st.session_state.student_name=name
    page=st.radio("Navigate", ["Dashboard","Upload PDF","Study Material","AI Tutor","Question Generator","Test","Performance","Study Plan","Settings"])
    st.caption("Personalized learning from your PDFs")

student_id=db.get_or_create_student(st.session_state.student_name)
ai=st.session_state.ai_service; docs=db.documents(student_id); topics=db.document_topics(student_id); material=db.material(student_id)
attempts, topic_scores=db.analytics(student_id); metrics=db.dashboard(student_id)

def heading(title, subtitle): st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',unsafe_allow_html=True)

if page=="Dashboard":
    heading(f"Welcome back, {st.session_state.student_name}", "Turn study material into a focused, adaptive learning journey.")
    cols=st.columns(5)
    for col, args in zip(cols, [("Study sessions",metrics["sessions"],"recorded activities"),("Tests attempted",metrics["tests"],"all time"),("Average score",f'{metrics["average"]}%',"test average"),("Strongest",metrics["strong"],"best topic"),("Needs focus",metrics["weak"],"priority topic")]):
        with col: card(*args)
    st.subheader("Recommended next study session")
    st.info(next_session(topic_scores))
    if attempts:
        df=pd.DataFrame(attempts); st.plotly_chart(px.line(df,x="created_at",y="score",markers=True,title="Recent performance",range_y=[0,100]),use_container_width=True)
    else:
        d1,d2=demo_data(); st.caption("Demo preview — your chart appears after your first test.")
        st.plotly_chart(px.line(d1,x="date",y="score",markers=True,title="Example performance trend",range_y=[0,100]),use_container_width=True)

elif page=="Upload PDF":
    heading("Upload study material", "PDF text is extracted locally, then Gemini builds structured learning material.")
    if not ai.ready: st.warning("Gemini is not configured yet. You can upload files, but AI analysis needs GEMINI_API_KEY in .env.")
    files=st.file_uploader("Choose one or more PDFs",type=["pdf"],accept_multiple_files=True)
    if files and st.button("Process and analyze PDFs",type="primary"):
        for file in files:
            try:
                with st.spinner(f"Reading and analyzing {file.name}..."):
                    text,pages=extract_pdf(file); analysis=ai.analyze(text)
                    found=analysis.get("topics",[])
                    if not found: found=[{"name":"General material","description":"Material overview"}]
                    db.save_document(student_id,file.name,pages,text,analysis,found); db.log_session(student_id,"Document",f"Processed {file.name}")
                st.success(f"Processed {file.name}: {pages} pages, {len(text):,} characters, {len(found)} topics.")
            except Exception as e: st.error(f"{file.name}: {e}")
        st.rerun()
    if docs:
        st.subheader("Your documents")
        st.dataframe(pd.DataFrame([{ "Name":d["filename"],"Pages":d["pages"],"Extracted text":f'{d["text_size"]:,} characters',"Uploaded":d["created_at"]} for d in docs]),hide_index=True,use_container_width=True)

elif page=="Study Material":
    heading("Study material", "Summaries, definitions, formulas, and concepts from your uploaded PDFs.")
    if docs:
        selected=st.selectbox("Document",docs,format_func=lambda d:d["filename"])
        a=json.loads(selected["summary_json"] or "{}")
        st.subheader("Short summary"); st.write(a.get("short_summary","Analysis was not available for this document."))
        st.subheader("Detailed summary"); st.write(a.get("detailed_summary","—"))
        c1,c2=st.columns(2)
        with c1:
            st.subheader("Important points"); st.markdown("\n".join(f"- {x}" for x in a.get("important_points",[])) or "—")
            st.subheader("Key definitions")
            for x in a.get("definitions",[]): st.markdown(f"**{x.get('term','Term')}** — {x.get('meaning','')}")
        with c2:
            st.subheader("Topics")
            for x in a.get("topics",[]): st.markdown(f"- **{x.get('name','Topic')}** — {x.get('description','')}")
            st.subheader("Formulas & concepts"); st.markdown("\n".join(f"- {x}" for x in a.get("formulas",[])+a.get("concepts",[])) or "—")
    else: st.info("Process a PDF to see its study material.")

elif page=="AI Tutor":
    heading("AI Tutor", "Ask grounded questions about your uploaded material.")
    if require_material(material):
        for msg in st.session_state.chat:
            with st.chat_message(msg["role"]): st.write(msg["content"])
        prompt=st.chat_input("Ask about your material…")
        if prompt:
            st.session_state.chat.append({"role":"user","content":prompt})
            with st.chat_message("user"): st.write(prompt)
            with st.chat_message("assistant"):
                try:
                    with st.spinner("Thinking..."): answer=ai.tutor(material,st.session_state.chat,prompt)
                    st.write(answer); st.session_state.chat.append({"role":"assistant","content":answer}); db.log_session(student_id,"Tutor","Asked tutor")
                except Exception as e: st.error(str(e))
        if st.button("Clear conversation"): st.session_state.chat=[]; st.rerun()

elif page=="Question Generator":
    heading("Question generator", "Create AI-generated practice questions from a chosen topic.")
    if require_material(material):
        c1,c2,c3,c4=st.columns(4)
        with c1: topic=st.selectbox("Topic",topics or ["General material"])
        with c2: count=st.slider("Questions",1,15,5)
        with c3: difficulty=st.selectbox("Difficulty",["Easy","Medium","Hard"])
        with c4: kind=st.selectbox("Type",["MCQ","True/False","Short-answer","Descriptive"])
        if st.button("Generate questions",type="primary"):
            try:
                with st.spinner("Creating grounded questions..."): qs=ai.generate_questions(material,topic,difficulty,kind,count); db.save_questions(student_id,qs); db.log_session(student_id,topic,"Generated practice")
                st.success(f"Saved {len(qs)} questions. They are ready for Test mode.")
                for i,q in enumerate(qs,1):
                    with st.expander(f"{i}. {q['question']}"):
                        st.write(q.get("options",[])); st.markdown(f"**Answer:** {q['answer']}\n\n**Why:** {q['explanation']}")
            except Exception as e: st.error(str(e))

elif page=="Test":
    heading("Test mode", "Test yourself and feed the adaptive learning engine.")
    if require_material(material):
        if st.session_state.test is None:
            c1,c2,c3=st.columns(3)
            with c1: topic=st.selectbox("Topic",topics or ["General material"],key="test_topic")
            with c2: difficulty=st.selectbox("Difficulty",["Easy","Medium","Hard"],key="test_diff")
            with c3: count=st.slider("Questions",1,15,5,key="test_count")
            if st.button("Start test",type="primary"):
                qs=db.recent_questions(student_id,topic,difficulty,count)
                if len(qs)<count:
                    try:
                        with st.spinner("Preparing test..."):
                            generated=ai.generate_questions(material,topic,difficulty,"MCQ",count); db.save_questions(student_id,generated); qs=db.recent_questions(student_id,topic,difficulty,count)
                    except Exception as e: st.error(str(e)); qs=[]
                if qs: st.session_state.test={"topic":topic,"difficulty":difficulty,"questions":qs}; st.rerun()
        else:
            test=st.session_state.test; st.caption(f"{test['topic']} · {test['difficulty']} · {len(test['questions'])} questions")
            with st.form("test_form"):
                choices=[]
                for i,q in enumerate(test["questions"],1):
                    st.markdown(f"**{i}. {q['question']}**")
                    opts=q["options"] or ["True","False"]
                    choices.append(st.radio("Answer",opts,key=f"answer_{q['id']}"))
                submitted=st.form_submit_button("Submit test",type="primary")
            if submitted:
                answers=[{"id":q["id"],"topic":q["topic"],"selected":x,"correct":x.strip().lower()==q["correct_answer"].strip().lower()} for q,x in zip(test["questions"],choices)]
                db.save_attempt(student_id,test["topic"],test["difficulty"],answers); score=round(100*sum(a["correct"] for a in answers)/len(answers),1)
                st.session_state.test=None; st.success(f"Test complete — {sum(a['correct'] for a in answers)}/{len(answers)} correct ({score}%)."); st.balloons(); st.rerun()

elif page=="Performance":
    heading("Performance analysis", "See your trajectory, strengths, and the topics that need attention.")
    if attempts:
        df=pd.DataFrame(attempts); td=pd.DataFrame(topic_scores)
        insight=summary(attempts,topic_scores)
        st.metric("Latest change",f"{insight['trend']:+.1f}%", "compared with earlier average")
        c1,c2=st.columns(2)
        with c1: st.plotly_chart(px.line(df,x="created_at",y="score",markers=True,title="Score over time",range_y=[0,100]),use_container_width=True)
        with c2: st.plotly_chart(px.bar(td,x="topic",y="score",color="score",range_y=[0,100],title="Topic-wise performance"),use_container_width=True)
        st.write("**Strong topics:** "+(", ".join(insight["strong"]) or "Keep practicing to establish a strength.")+"  ")
        st.write("**Needs attention:** "+(", ".join(insight["weak"]) or "None — excellent work!"))
        st.dataframe(df[["topic","difficulty","total_questions","correct_answers","score","created_at"]],hide_index=True,use_container_width=True)
    else:
        d1,d2=demo_data(); st.info("No test history yet. This clearly labelled demo shows what your dashboard will look like.")
        st.plotly_chart(px.bar(d2,x="topic",y="score",color="score",range_y=[0,100],title="Demo topic performance"),use_container_width=True)

elif page=="Study Plan":
    heading("Personalized study plan", "The plan adapts after every test, putting repeated low scores first.")
    for i,item in enumerate(plan(topic_scores),1):
        with st.container(border=True):
            st.subheader(f"Priority {i}: {item['topic']}")
            st.caption(f"{item['level']} · Current average: {item['score']}%")
            st.markdown("\n".join(f"- {task}" for task in item["tasks"]))
    st.caption("Rules: below 50% → revision + easy questions; 50–75% → revision + medium questions; above 75% → harder questions or the next topic.")

else:
    heading("Settings", "Configure your account and understand how your data is handled.")
    st.write("**Gemini status:** "+("Connected" if ai.ready else "API key missing"))
    st.info("Create a `.env` file beside app.py, add `GEMINI_API_KEY=your_key`, then restart Streamlit. Your key is never shown in this interface.")
    st.write(f"**Database:** `{db.DB_PATH.name}` — stored locally in the project's data folder.")
