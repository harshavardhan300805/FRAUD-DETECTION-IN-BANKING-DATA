"""Train the Random Forest and record metrics for all models.  Run: python train_model.py"""
import json, pickle
from pathlib import Path
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.ensemble import RandomForestClassifier, AdaBoostClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from userapp.fraud import BASE, load_pickle, features

df = pd.read_csv(BASE / 'media/dataset/fraud_detection.csv')
X, y = features(df, load_pickle('encoder/encoder.pkl')), df['isFraud']
raw = X.drop(columns=['errOrig', 'errDest'])
rf = RandomForestClassifier(n_estimators=100, random_state=1)
models = {'Random Forest': (rf, X), 'AdaBoost': (AdaBoostClassifier(random_state=1), raw),
          'Logistic Regression': (LogisticRegression(max_iter=1000), raw), 'Multinomial NB': (MultinomialNB(), raw)}
cv = StratifiedKFold(5, shuffle=True, random_state=42)
out = {}
for name, (model, data) in models.items():
    r = cross_validate(model, data, y, cv=cv, scoring=['accuracy', 'precision', 'recall'])
    out[name] = {k: round(float(r['test_' + k].mean()) * 100, 2) for k in ['accuracy', 'precision', 'recall']}
    print(name, out[name])
(BASE / 'algorithms/metrics.json').write_text(json.dumps(out))
with open(BASE / 'algorithms/algo/RandomForest.pkl', 'wb') as f:
    pickle.dump(rf.fit(X, y), f, protocol=4)
