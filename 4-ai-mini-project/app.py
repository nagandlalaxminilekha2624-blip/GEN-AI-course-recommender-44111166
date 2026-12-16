"""Online Course Recommender (AI-54) - Streamlit UI."""
import io
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import recommender as rec
from llm import MODEL_NAME, make_chat_fn

load_dotenv()
SAMPLE_CSV = Path(__file__).parent / "data" / "course_catalogue.csv"

st.set_page_config(page_title="Online Course Recommender", page_icon="🎓", layout="wide")


def get_api_key():
    """GROQ_API_KEY from st.secrets (Streamlit Cloud) or .env / environment (local)."""
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        key = None
    return key or os.getenv("GROQ_API_KEY")


@st.cache_data(show_spinner=False)
def load_catalogue(file_bytes: bytes):
    return rec.clean_catalogue(rec.read_catalogue(io.BytesIO(file_bytes)))


st.title("🎓 Online Course Recommender")
st.caption("Describe your goal and get an ordered course path from your catalogue.")
st.info("The path is a **suggestion, not a guarantee** of a job or certificate. "
        "Only courses from the uploaded catalogue are used. Do not upload personal or confidential data.")

with st.sidebar:
    st.header("Settings")
    st.caption(f"Model: `{MODEL_NAME}` (via Groq)")
    default_weekly = st.number_input("Weekly hours (if my goal doesn't say)", 1, 80, 8)
    default_weeks = st.number_input("Weeks available (if my goal doesn't say)", 1, 104, 12)
    max_attempts = st.slider("Max AI attempts (re-prompts on failed checks)", 1, 4, 3)
    use_sample = st.checkbox("Use the bundled sample catalogue", value=False)

# ------------------------------------------------------------------ 1. CSV upload + validation
uploaded = st.file_uploader("Upload course_catalogue.csv", type=["csv"])
if uploaded is not None:
    data = uploaded.getvalue()
elif use_sample:
    data = SAMPLE_CSV.read_bytes()
else:
    st.info("Upload a catalogue CSV, or tick **Use the bundled sample catalogue** in the sidebar.")
    st.stop()

try:
    df, notes = load_catalogue(data)
except rec.CatalogueError as exc:
    st.error(f"❌ {exc}")
    st.stop()

if notes:
    with st.expander(f"⚠️ {len(notes)} data warning(s)", expanded=True):
        for n in notes:
            st.warning(n)

c1, c2, c3 = st.columns(3)
c1.metric("Courses", len(df))
c2.metric("Providers", df["provider"].nunique())
c3.metric("Total catalogue hours", f"{df['hours'].sum():g}")
st.dataframe(df, width="stretch", height=240)

with st.expander("🔎 Filter the catalogue by level and skill"):
    f1, f2 = st.columns(2)
    levels = f1.multiselect("Level", rec.LEVELS)
    skill_text = f2.text_input("Skill keyword(s), comma separated", placeholder="sql, python")
    filtered = rec.filter_courses(df, levels, skill_text.split(","))
    st.write(f"**{len(filtered)}** course(s), **{filtered['hours'].sum():g}** hours in total")
    st.dataframe(filtered, width="stretch", height=220)

# ------------------------------------------------------------------ 2. goal
st.subheader("Your goal")
goal_text = st.text_area(
    "Describe your goal, current level and time",
    placeholder="I'm a beginner and want to become a data analyst in 3 months, 10 hours a week.",
    height=100,
)

if st.button("Build my learning path", type="primary"):
    if not goal_text.strip():
        st.warning("Please describe your goal first.")
        st.stop()
    api_key = get_api_key()
    if not api_key:
        st.error("GROQ_API_KEY not found. Add it to `.env` (local) or to the app Secrets (Streamlit Cloud).")
        st.stop()
    chat_fn = make_chat_fn(api_key)

    # ---- step 1: extract goal / level / weekly hours as JSON
    try:
        with st.spinner("Understanding your goal..."):
            raw = chat_fn(rec.load_prompt("extract_goal_system.txt"), goal_text.strip())
            profile, pnotes = rec.parse_profile(raw, default_weekly, default_weeks)
    except rec.InvalidAIOutput:
        st.error("The AI returned an unreadable answer. Please rephrase your goal and try again.")
        st.stop()
    except rec.ProfileError as exc:
        st.warning(str(exc))
        st.stop()
    except rec.LLMError as exc:
        st.error(f"⚠️ {exc}")
        st.stop()

    st.markdown("#### What I understood")
    st.json(profile, expanded=False)
    for n in pnotes:
        st.caption(f"ℹ️ {n}")

    # ---- step 2: ordered path, validated in Python (prerequisites + time fit)
    try:
        with st.spinner("Building and checking your path..."):
            result = rec.build_learning_path(
                df, profile, chat_fn,
                rec.load_prompt("build_path_system.txt"),
                rec.load_prompt("build_path_user.txt"),
                rec.load_prompt("retry_feedback.txt"),
                max_attempts=max_attempts,
            )
    except rec.NoCandidatesError:
        st.warning("No course in this catalogue matches your goal. Try another goal or upload a larger catalogue.")
        st.stop()
    except rec.LLMError as exc:
        st.error(f"⚠️ {exc}")
        st.stop()

    fit = result.fit
    st.markdown("#### Time check")
    m1, m2, m3 = st.columns(3)
    m1.metric("Path hours", f"{fit['total_hours']:g}")
    m2.metric("Your available hours", f"{fit['available_hours']:g}")
    m3.metric("Weeks needed", fit["weeks_needed"])

    if not result.ok:
        st.error(f"I could not produce a path that passes all checks after {result.attempts} attempt(s):")
        for e in result.errors:
            st.write(f"- {e}")
        if fit["total_hours"] > fit["available_hours"]:
            st.warning(
                f"Your goal needs about **{fit['total_hours']:g} h** but you have "
                f"**{fit['available_hours']:g} h**. You would need ~**{fit['weekly_hours_needed']:g} h/week** "
                f"for {profile['duration_weeks']} week(s), or about {fit['weeks_needed']} week(s) at "
                f"{profile['weekly_hours']:g} h/week."
            )
        if result.path.empty and not result.candidates.empty:
            # No usable path at all: compute (with pandas) the shortest relevant course incl. prerequisites.
            pre_map = dict(zip(df["course_id"], df["prerequisite_id"]))
            hrs = dict(zip(df["course_id"], df["hours"]))
            shortest = min(hrs[c] + sum(hrs[a] for a in rec.prereq_chain(c, pre_map))
                           for c in result.candidates["course_id"])
            if shortest > fit["available_hours"]:
                st.warning(
                    f"Not enough time: even the shortest relevant course (with its prerequisites) needs "
                    f"**{shortest:g} h**, but you only have **{fit['available_hours']:g} h**. "
                    "Increase your weekly hours or the number of weeks."
                )
        if not result.path.empty:
            st.caption("Last attempt (NOT valid - shown for reference only):")
            st.dataframe(result.path[["course_id", "title", "level", "hours"]], width="stretch")
        st.stop()

    st.success(f"✅ Prerequisite order and time fit verified ({result.attempts} attempt(s)). "
               f"{fit['total_hours']:g} h fits in {fit['available_hours']:g} h.")

    # ---- output: explanations, timeline, weekly schedule
    st.markdown("#### Your learning path - and why")
    for row, sched in zip(result.path.itertuples(), result.schedule.itertuples()):
        pre = f" · needs `{row.prerequisite_id}`" if row.prerequisite_id else ""
        st.markdown(f"**{sched.order}. {row.title}** (`{row.course_id}`) — {row.level}, {row.hours:g} h, "
                    f"{sched.when}{pre}\n\n{row.reason}")

    st.markdown("#### Timeline")
    st.bar_chart(result.schedule.set_index("title")["hours"])
    sched_view = result.schedule[["order", "course_id", "title", "hours", "when"]]
    st.dataframe(sched_view, width="stretch", hide_index=True)

    last_week = int(result.schedule["end_week"].max())
    weekly_rows = [
        {"Week": w, "Study": ", ".join(
            result.schedule.loc[(result.schedule["start_week"] <= w) & (result.schedule["end_week"] >= w), "title"])}
        for w in range(1, last_week + 1)
    ]
    st.markdown("#### Weekly schedule")
    st.dataframe(pd.DataFrame(weekly_rows), width="stretch", hide_index=True)
    st.caption("Suggestion only - finishing these courses does not guarantee a job or certificate.")
