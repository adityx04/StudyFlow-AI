import json

def analysis_prompt(text: str) -> str:
    return f'''Analyze the following study material. Return ONLY valid JSON with keys: short_summary (string), detailed_summary (string), important_points (array strings), definitions (array objects with term and meaning), formulas (array strings), concepts (array strings), topics (array objects with name and description). Identify 3-10 major study topics. Do not invent material.\nMATERIAL:\n{text[:30000]}'''

def questions_prompt(text: str, topic: str, difficulty: str, kind: str, count: int) -> str:
    return f'''Using ONLY the supplied material, generate {count} {difficulty} {kind} questions about "{topic}". Return ONLY a JSON array. Each object must have: topic, type, difficulty, question, options (exactly 4 strings for MCQ; [] otherwise), answer, explanation. For true/false answer exactly True or False. Answers must be supported by material.\nMATERIAL:\n{text[:30000]}'''

def tutor_prompt(text: str, history: list[dict], question: str) -> str:
    h="\n".join(f'{x["role"]}: {x["content"]}' for x in history[-6:])
    return f'''You are a careful study tutor. Answer using primarily the supplied material. If the material does not contain the answer, say that clearly rather than guessing. Explain simply, with an example only if supported or clearly labelled illustrative. End with 2-4 key takeaways.\nMATERIAL:\n{text[:30000]}\nCHAT:\n{h}\nSTUDENT: {question}'''
