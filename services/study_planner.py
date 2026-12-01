def plan(topic_scores: list[dict]) -> list[dict]:
    if not topic_scores: return [{"topic":"Upload a study PDF","score":0,"level":"Getting started","tasks":["Upload material", "Generate questions", "Take a short baseline test"]}]
    result=[]
    for item in sorted(topic_scores,key=lambda x:x["score"]):
        s=item["score"]
        if s<50: level="High priority"; tasks=["Revise core ideas and definitions","Work through one example","Solve 5 easy questions","Take a mini test"]
        elif s<=75: level="Medium priority"; tasks=["Review incorrect concepts","Solve 5 medium questions","Take a mini test"]
        else: level="Progressing well"; tasks=["Try 5 hard questions","Move to the next related topic"]
        result.append({"topic":item["topic"],"score":s,"level":level,"tasks":tasks})
    return result

def next_session(topic_scores: list[dict]) -> str:
    p=plan(topic_scores)[0]
    return f"Recommended topic: {p['topic']} — average score {p['score']}%. {p['level']}: {p['tasks'][0]}."
