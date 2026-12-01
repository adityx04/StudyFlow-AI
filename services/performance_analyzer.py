def summary(attempts: list[dict], topics: list[dict]) -> dict:
    if not attempts: return {"trend":0,"strong":[],"weak":[]}
    scores=[x["score"] for x in attempts]; trend=round(scores[-1]-(sum(scores[:-1])/len(scores[:-1])),1) if len(scores)>1 else 0
    return {"trend":trend,"strong":[x["topic"] for x in topics if x["score"]>=75],"weak":[x["topic"] for x in topics if x["score"]<75]}

def demo_data():
    import pandas as pd
    return pd.DataFrame({"date":["Week 1","Week 2","Week 3","Week 4"],"score":[52,61,68,74]}), pd.DataFrame({"topic":["Graphs","Trees","Arrays","Sorting"],"score":[42,58,86,78]})
