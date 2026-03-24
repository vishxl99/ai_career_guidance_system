from flask import Flask, render_template, request, redirect, url_for
import pandas as pd

app = Flask(__name__)


# ---------- SCORE CALCULATION ----------
def calculate_scores(a):

    analytical = int(a["q1"]) + int(a["q2"]) + int(a["q9"]) + int(a["q10"])
    technical  = int(a["q3"]) + int(a["q4"]) + int(a["q11"]) + int(a["q12"])
    leadership = int(a["q5"]) + int(a["q6"]) + int(a["q13"]) + int(a["q14"])
    risk       = int(a["q7"]) + int(a["q8"]) + int(a["q15"]) + int(a["q16"])

    scores = {
        "analytical": analytical // 2,
        "creative": 10 - (analytical // 2),
        "technical": technical // 2,
        "social": 10 - (technical // 2),
        "leadership": leadership // 2,
        "risk": risk // 2
    }

    return scores


# ---------- CAREER RECOMMENDATION ----------
def recommend_career(user_scores, profile):

    df = pd.read_csv("data/careers_india_ai_dataset.csv")

    stream = profile["stream"]
    marks = int(profile["twelfth"])
    field = profile["interest"]
    study = profile["study"]
    location = profile["location"]
    salary_pref = profile["salary"]

    # ---------- STEP 1: STRICT FIELD FILTER ----------
    df = df[df["field"] == field]

    if df.empty:
        return []

    # ---------- STEP 2: ELIGIBILITY SCORE ----------
    df["eligibility"] = 0

    df.loc[(df["min_stream"] == stream) | (df["min_stream"] == "Any"), "eligibility"] += 40
    df.loc[df["min_marks"] <= marks, "eligibility"] += 40
    df.loc[(df["study_level"] == study) | (df["study_level"] == "Any"), "eligibility"] += 20

    # ---------- STEP 3: GOAL ALIGNMENT ----------
    df["goal_score"] = 0

    if location != "No Preference":
        df.loc[(df["location"] == location) | (df["location"] == "Any"), "goal_score"] += 20

    df.loc[df["avg_salary"] == salary_pref, "goal_score"] += 20

    # ---------- STEP 4: PERSONALITY FIT ----------
    df["personality"] = (
        10 - abs(df["analytical"] - user_scores["analytical"]) +
        10 - abs(df["creative"] - user_scores["creative"]) +
        10 - abs(df["technical"] - user_scores["technical"]) +
        10 - abs(df["social"] - user_scores["social"]) +
        10 - abs(df["leadership"] - user_scores["leadership"]) +
        10 - abs(df["risk"] - user_scores["risk"])
    )

    # ---------- STEP 5: FINAL WEIGHTED SCORE ----------
    df["final_score"] = (
        df["eligibility"] * 3 +      # MOST IMPORTANT
        df["goal_score"] * 2 +       # VERY IMPORTANT
        df["personality"]            # REFINEMENT
    )

    best = df.sort_values("final_score", ascending=False).head(5)

    best = best.fillna("")

    records = best.to_dict("records")

    for r in records:
        r["explanation"] = generate_explanation(r, profile, user_scores)

    return records

# ---------- ROUTES ----------

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/profile")
def profile():
    return render_template("profile.html")


@app.route("/test")
def test():
    if not request.args:
        return redirect(url_for('profile'))

    profile = request.args.to_dict()
    return render_template("test.html", profile=profile)


@app.route("/result", methods=["POST"])
def result():

    data = request.form.to_dict()

    profile = {
        "stream": data["stream"],
        "twelfth": data["twelfth"],
        "interest": data["interest"],
        "salary": data["salary"],
        "location": data["location"],
        "study": data["study"]
    }

    answers = {k: v for k, v in data.items() if k.startswith("q")}

    scores = calculate_scores(answers)
    careers = recommend_career(scores, profile)

    return render_template("result.html", careers=careers)

def generate_explanation(career, profile, scores):

    reasons = []

    # Field match
    reasons.append(f"You selected the field: {profile['interest']}")

    # Academic eligibility
    reasons.append(f"Your stream ({profile['stream']}) meets eligibility requirements")

    reasons.append(f"Your marks ({profile['twelfth']}%) qualify for this career")

    # Personality insights
    if scores["technical"] >= 7:
        reasons.append("Your strong technical aptitude suits this role")

    if scores["analytical"] >= 7:
        reasons.append("High analytical ability aligns with job demands")

    if scores["creative"] >= 7:
        reasons.append("Your creativity supports innovation in this field")

    if scores["social"] >= 7:
        reasons.append("Your interpersonal skills are beneficial for this career")

    if scores["leadership"] >= 7:
        reasons.append("Leadership tendencies fit advanced roles")

    return " • ".join(reasons)  


if __name__ == "__main__":
    app.run(debug=True)