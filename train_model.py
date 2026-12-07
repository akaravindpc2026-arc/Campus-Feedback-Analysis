"""Train campus/student feedback sentiment models from the public EduRABSA ASTE dataset."""
from pathlib import Path
import json, re, warnings
import pandas as pd
import joblib
from datasets import load_dataset, DatasetDict
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'; MODELS = ROOT / 'models'; REPORTS = ROOT / 'reports'
for p in (DATA, MODELS, REPORTS): p.mkdir(exist_ok=True)
DATASET_ID = 'yhua219/EduRABSA_ASTE'


def clean_text(value):
    value = str(value or '').lower()
    value = re.sub(r'https?://\S+|www\.\S+', ' ', value)
    value = re.sub(r'[^a-z0-9\s\']', ' ', value)
    return re.sub(r'\s+', ' ', value).strip()


def load_public_dataset():
    """Download the actual public dataset; never silently substitute fabricated data."""
    ds = load_dataset(DATASET_ID)
    frames = []
    splits = ds.items() if isinstance(ds, DatasetDict) else [('data', ds)]
    for split_name, split in splits:
        part = split.to_pandas()
        part['source_split'] = split_name
        frames.append(part)
    raw = pd.concat(frames, ignore_index=True)
    required = {'text', 'output'}
    if not required.issubset(raw.columns):
        raise ValueError(f'Unexpected dataset schema. Expected {required}; got {set(raw.columns)}')
    raw.to_csv(DATA / 'edurabsa_aste_source.csv', index=False)
    return raw


def parse_output(value):
    if isinstance(value, str):
        try: value = json.loads(value)
        except Exception: return []
    if isinstance(value, dict): value = [value]
    return value if isinstance(value, list) else []


def build_tables(raw):
    docs, aspects = [], []
    for _, row in raw.iterrows():
        text = str(row.get('text', '')).strip()
        if not text: continue
        annotations = parse_output(row.get('output'))
        valid = [a for a in annotations if isinstance(a, dict) and str(a.get('sentiment','')).lower() in {'positive','negative','neutral'}]
        if not valid: continue
        labels = [str(a['sentiment']).title() for a in valid]
        # Majority aspect polarity provides a transparent document-level target.
        counts = pd.Series(labels).value_counts()
        doc_label = counts.index[0]
        docs.append({'id': row.get('id',''), 'text': text, 'clean_text': clean_text(text), 'sentiment': doc_label,
                     'annotation_count': len(valid), 'source_split': row.get('source_split','')})
        for a in valid:
            aspect = str(a.get('aspect') or '').strip()
            opinion = str(a.get('opinion') or '').strip()
            if aspect.lower() == 'null': aspect = 'Unspecified aspect'
            aspects.append({'id': row.get('id',''), 'review': text, 'aspect': aspect,
                            'opinion': opinion, 'sentiment': str(a['sentiment']).title()})
    doc_df = pd.DataFrame(docs).drop_duplicates(subset=['text']).reset_index(drop=True)
    aspect_df = pd.DataFrame(aspects).drop_duplicates().reset_index(drop=True)
    doc_df.to_csv(DATA / 'student_feedback.csv', index=False)
    aspect_df.to_csv(DATA / 'aspect_sentiment_annotations.csv', index=False)
    return doc_df, aspect_df


def main():
    print(f'Downloading {DATASET_ID} ...')
    raw = load_public_dataset()
    docs, aspects = build_tables(raw)
    if docs.empty or docs['sentiment'].nunique() < 2:
        raise RuntimeError('Not enough labelled examples to train a useful model.')
    X_train, X_test, y_train, y_test = train_test_split(
        docs['clean_text'], docs['sentiment'], test_size=0.20, random_state=42, stratify=docs['sentiment'])
    model = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1,2), min_df=2, max_features=30000, sublinear_tf=True, stop_words='english')),
        ('classifier', LogisticRegression(max_iter=2000, class_weight='balanced', C=2.0))
    ])
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    metrics = {'dataset_id': DATASET_ID, 'document_rows': int(len(docs)), 'aspect_annotation_rows': int(len(aspects)),
               'train_rows': int(len(X_train)), 'test_rows': int(len(X_test)),
               'accuracy': float(accuracy_score(y_test, pred)), 'macro_f1': float(f1_score(y_test, pred, average='macro')),
               'classification_report': classification_report(y_test, pred, output_dict=True, zero_division=0),
               'confusion_matrix': confusion_matrix(y_test, pred, labels=['Negative','Neutral','Positive']).tolist(),
               'labels': ['Negative','Neutral','Positive']}
    joblib.dump(model, MODELS / 'sentiment_pipeline.joblib')
    (REPORTS / 'model_metrics.json').write_text(json.dumps(metrics, indent=2))
    pd.DataFrame(classification_report(y_test, pred, output_dict=True, zero_division=0)).T.to_csv(REPORTS / 'classification_report.csv')
    print(f"Rows: {len(docs):,} reviews | {len(aspects):,} aspect annotations")
    print(f"Hold-out accuracy: {metrics['accuracy']:.3f} | macro-F1: {metrics['macro_f1']:.3f}")
    print('Saved data, model and metrics in the project directory.')

if __name__ == '__main__': main()
