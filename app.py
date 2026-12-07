"""Interactive student feedback analytics dashboard."""
from pathlib import Path
import json, re
import joblib
import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parent
DATA = ROOT
MODELS = ROOT
REPORTS = ROOT
st.set_page_config(page_title='Campus Feedback Intelligence', page_icon='🎓', layout='wide')
px.defaults.template = "plotly_dark"
st.markdown("""
<style>
/* PREMIUM DARK CAMPUS THEME */

.stApp {
    background:
        radial-gradient(ellipse at 10% 5%, #183653 0%, transparent 42%),
        radial-gradient(ellipse at 90% 35%, #102c3d 0%, transparent 40%),
        linear-gradient(145deg, #080f1c, #101b2b 55%, #0b1725);
    color: #edf4fb;
}

.main .block-container {
    padding: 2.5rem 3rem 4rem;
    max-width: 1450px;
}

/* HERO SECTION */
.hero {
    padding: 48px 42px;
    border-radius: 24px;
    background:
        radial-gradient(circle at 85% 20%, #387da0 0%, transparent 38%),
        linear-gradient(120deg, #102a43, #164b68);
    border: 1px solid rgba(255,255,255,.12);
    box-shadow: 0 20px 55px rgba(0,0,0,.25);
    margin-bottom: 30px;
    animation: heroEnter 1s ease-out both;
}

.hero h1 {
    color: white;
    font-size: clamp(2rem, 5vw, 3.5rem);
    font-weight: 800;
    letter-spacing: -1.5px;
}

.hero p {
    color: #c8ddeb;
    font-size: 1.08rem;
    line-height: 1.8;
}

/* GLASS METRIC CARDS */
[data-testid="stMetric"] {
    background: linear-gradient(145deg,#1f374e,#112336);
    padding: 24px;
    border: 1px solid rgba(160,205,230,.17);
    border-radius: 18px;
    box-shadow: 0 12px 30px rgba(0,0,0,.16);
    transition: transform .3s ease, box-shadow .3s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 18px 38px rgba(0,0,0,.3);
}

[data-testid="stMetricLabel"] p {
    color: #a9bfd1 !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: white !important;
    font-weight: 800 !important;
}

/* HEADINGS */
h1, h2, h3 {
    color: #e7f3fb !important;
    font-weight: 700 !important;
}

/* BUTTONS */
.stButton > button {
    border: 1px solid rgba(100,190,220,.35);
    border-radius: 12px;
    padding: 12px 24px;
    background: linear-gradient(110deg,#17658a,#2385a0);
    color: white;
    font-weight: 700;
    transition: all .25s ease;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(35,133,160,.3);
}

/* INPUTS */
.stTextArea textarea, .stTextInput input {
    background: #14263a !important;
    color: white !important;
    border: 1px solid #304b64 !important;
    border-radius: 12px !important;
}

/* DATA TABLE */
[data-testid="stDataFrame"] {
    border: 1px solid #30465c;
    border-radius: 14px;
    overflow: hidden;
}

/* ENTRANCE ANIMATION */
@keyframes heroEnter {
    from {
        opacity: 0;
        transform: translateY(18px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* SCROLL ANIMATIONS */
@keyframes scrollReveal {
    from {
        opacity: .25;
        transform: translateY(24px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@supports (animation-timeline: view()) {
    [data-testid="stMetric"],
    [data-testid="stPlotlyChart"],
    [data-testid="stDataFrame"] {
        animation: scrollReveal linear both;
        animation-timeline: view();
        animation-range: entry 0% entry 35%;
    }
}

/* MOBILE RESPONSIVE */
@media (max-width: 768px) {
    .main .block-container {
        padding: 1.2rem 1rem 3rem;
    }

    .hero {
        padding: 30px 22px;
    }

    [data-testid="stMetric"] {
        padding: 16px;
    }
}

/* ACCESSIBILITY */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}

/* ===== PREMIUM INTERACTION ANIMATIONS ===== */

/* Smooth scrolling */
html {
    scroll-behavior: smooth;
}

/* Section reveal */
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"] {
    animation: sectionReveal .9s ease both;
}

@keyframes sectionReveal {
    from {
        opacity: 0;
        transform: translateY(35px);
        filter: blur(3px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
        filter: blur(0);
    }
}

/* Growing bar chart */
.js-plotly-plot .barlayer .trace path {
    transform-box: fill-box;
    transform-origin: center bottom;
    animation: barGrow 1.15s cubic-bezier(.2,.8,.2,1) both;
}

@keyframes barGrow {
    from {
        transform: scaleY(.03);
        opacity: .25;
    }
    to {
        transform: scaleY(1);
        opacity: 1;
    }
}

/* Smooth chart transitions */
.js-plotly-plot .plot {
    transition: opacity .5s ease, transform .5s ease;
}

/* Card hover and touch */
[data-testid="stMetric"],
[data-testid="stPlotlyChart"] {
    transition: transform .35s ease,
                box-shadow .35s ease;
}

[data-testid="stMetric"]:hover,
[data-testid="stPlotlyChart"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 16px 35px rgba(30,150,200,.16);
}

/* Button interaction */
.stButton button {
    position: relative;
    overflow: hidden;
    transition: all .25s ease !important;
}

.stButton button:active {
    transform: scale(.96) !important;
    filter: brightness(1.2);
}

/* Input focus glow */
.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: #48c6df !important;
    box-shadow: 0 0 0 3px rgba(72,198,223,.15) !important;
}

/* Smooth links and controls */
button, a, input, textarea {
    transition: all .25s ease;
}

/* Chart line drawing */
.js-plotly-plot .scatterlayer .trace path.js-line {
    animation: lineDraw 1.5s ease both;
}

@keyframes lineDraw {
    from {
        stroke-dasharray: 1200;
        stroke-dashoffset: 1200;
    }
    to {
        stroke-dasharray: 1200;
        stroke-dashoffset: 0;
    }
}

/* Respect reduced motion preferences */
@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation: none !important;
        scroll-behavior: auto !important;
        transition: none !important;
    }
}

</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🎓 Campus Feedback Intelligence</h1><p>Student voice analytics · Sentiment insights · Aspect-level feedback exploration</p></div>', unsafe_allow_html=True)

@st.cache_data
def load_data():
    f = DATA / 'student_feedback.csv'; a = DATA / 'aspect_sentiment_annotations.csv'
    if not f.exists() or not a.exists(): return None, None
    return pd.read_csv(f), pd.read_csv(a)

@st.cache_resource
def load_model():
    p = MODELS / 'sentiment_pipeline.joblib'
    return joblib.load(p) if p.exists() else None

df, aspects = load_data(); model = load_model()
if df is None or aspects is None or model is None:
    st.warning('Project data and trained model are not present yet. Run `python train_model.py` from the project folder first. The training script downloads the cited public dataset and builds all required files.')
    st.code('pip install -r requirements.txt\npython train_model.py\nstreamlit run app.py', language='bash')
    st.stop()

# Filters
with st.sidebar:
    st.header('Explore feedback')
    sentiments = sorted(df['sentiment'].dropna().unique().tolist())
    selected = st.multiselect('Sentiment', sentiments, default=sentiments)
    search = st.text_input('Search feedback text')
    st.caption('Dataset: EduRABSA ASTE (public tertiary student reviews)')
view = df[df['sentiment'].isin(selected)]
if search.strip(): view = view[view['text'].str.contains(search, case=False, na=False)]

c1,c2,c3,c4 = st.columns(4)
c1.metric('Student reviews', f'{len(view):,}')
c2.metric('Aspect annotations', f'{len(aspects):,}')
c3.metric('Positive share', f"{(view.sentiment.eq('Positive').mean()*100 if len(view) else 0):.1f}%")
c4.metric('Unique sentiment labels', f"{view.sentiment.nunique()}")

left,right = st.columns(2)
with left:
    counts = view['sentiment'].value_counts().rename_axis('Sentiment').reset_index(name='Reviews')
    st.subheader('Sentiment distribution')
    
/* ===== PREMIUM INTERACTION ANIMATIONS ===== */

/* Smooth scrolling */
html {
    scroll-behavior: smooth;
}

/* Section reveal */
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"] {
    animation: sectionReveal .9s ease both;
}

@keyframes sectionReveal {
    from {
        opacity: 0;
        transform: translateY(35px);
        filter: blur(3px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
        filter: blur(0);
    }
}

/* Growing bar chart */
.js-plotly-plot .barlayer .trace path {
    transform-box: fill-box;
    transform-origin: center bottom;
    animation: barGrow 1.15s cubic-bezier(.2,.8,.2,1) both;
}

@keyframes barGrow {
    from {
        transform: scaleY(.03);
        opacity: .25;
    }
    to {
        transform: scaleY(1);
        opacity: 1;
    }
}

/* Smooth chart transitions */
.js-plotly-plot .plot {
    transition: opacity .5s ease, transform .5s ease;
}

/* Card hover and touch */
[data-testid="stMetric"],
[data-testid="stPlotlyChart"] {
    transition: transform .35s ease,
                box-shadow .35s ease;
}

[data-testid="stMetric"]:hover,
[data-testid="stPlotlyChart"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 16px 35px rgba(30,150,200,.16);
}

/* Button interaction */
.stButton button {
    position: relative;
    overflow: hidden;
    transition: all .25s ease !important;
}

.stButton button:active {
    transform: scale(.96) !important;
    filter: brightness(1.2);
}

/* Input focus glow */
.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: #48c6df !important;
    box-shadow: 0 0 0 3px rgba(72,198,223,.15) !important;
}

/* Smooth links and controls */
button, a, input, textarea {
    transition: all .25s ease;
}

/* Chart line drawing */
.js-plotly-plot .scatterlayer .trace path.js-line {
    animation: lineDraw 1.5s ease both;
}

@keyframes lineDraw {
    from {
        stroke-dasharray: 1200;
        stroke-dashoffset: 1200;
    }
    to {
        stroke-dasharray: 1200;
        stroke-dashoffset: 0;
    }
}

/* Respect reduced motion preferences */
@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation: none !important;
        scroll-behavior: auto !important;
        transition: none !important;
    }
}

with right:
    st.subheader('Most discussed aspects')
    aspect_counts = aspects['aspect'].value_counts().head(12).rename_axis('Aspect').reset_index(name='Mentions')
    st.plotly_chart(px.bar(aspect_counts.sort_values('Mentions'), x='Mentions', y='Aspect', orientation='h', color='Mentions', color_continuous_scale='Blues'), use_container_width=True)

st.subheader('Sentiment by aspect')
valid_aspects = aspects[aspects['aspect'].ne('Unspecified aspect')]
pivot = valid_aspects.groupby(['aspect','sentiment']).size().reset_index(name='Mentions')
top = valid_aspects['aspect'].value_counts().head(12).index
pivot = pivot[pivot.aspect.isin(top)]
st.plotly_chart(px.bar(pivot, x='aspect', y='Mentions', color='sentiment', barmode='group',
    color_discrete_map={'Positive':'#16a085','Neutral':'#e0a12b','Negative':'#d9534f'}), use_container_width=True)

st.subheader('Try a feedback prediction')
user_text = st.text_area('Enter a student comment', placeholder='Example: The course materials are useful but the assessment instructions are unclear.')
if st.button('Analyse feedback', type='primary'):
    if not user_text.strip(): st.info('Enter a comment to analyse.')
    else:
        prediction = model.predict([re.sub(r'\s+',' ',user_text.lower()).strip()])[0]
        proba = model.predict_proba([user_text])[0]
        classes = model.classes_
        st.success(f'Predicted overall sentiment: **{prediction}**')
        st.plotly_chart(px.bar(pd.DataFrame({'Sentiment':classes,'Confidence':proba}), x='Sentiment', y='Confidence', color='Sentiment'), use_container_width=True)
        st.caption('This is a model prediction, not a verified judgement. Review context and mixed opinions may affect accuracy.')

st.subheader('Feedback records')
st.dataframe(view[['text','sentiment','annotation_count']].head(500), use_container_width=True, hide_index=True)
st.download_button('Download filtered feedback CSV', view.to_csv(index=False).encode('utf-8'), 'filtered_student_feedback.csv', 'text/csv')

metrics_path = REPORTS / 'model_metrics.json'
if metrics_path.exists():
    metrics = json.loads(metrics_path.read_text())
    with st.expander('Model evaluation and dataset notes'):
        st.write(f"Hold-out accuracy: **{metrics['accuracy']:.3f}** · Macro-F1: **{metrics['macro_f1']:.3f}**")
        st.json({'train_rows':metrics['train_rows'],'test_rows':metrics['test_rows'],'labels':metrics['labels']})
        st.caption('Evaluation uses a stratified 80/20 hold-out split. Scores are generated by train_model.py on the downloaded dataset.')
st.caption('Research dataset: EduRABSA ASTE. Public tertiary student reviews; not a survey of this specific campus. See DATASET_SOURCE.md for attribution and licence.')
