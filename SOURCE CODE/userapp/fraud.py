import pickle
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
COLS = ['type', 'amount', 'oldbalanceOrg', 'newbalanceOrig', 'oldbalanceDest', 'newbalanceDest']

def load_pickle(name):
    with open(BASE / 'algorithms' / name, 'rb') as f:
        return pickle.load(f)

def features(df, encoder):
    X = df[COLS].copy()
    X['type'] = encoder.transform(X['type'])
    X[COLS[1:]] = X[COLS[1:]].astype(float)
    X['errOrig'] = X.oldbalanceOrg - X.amount - X.newbalanceOrig
    X['errDest'] = X.oldbalanceDest + X.amount - X.newbalanceDest
    return X

def probabilities(df):
    X = features(df, load_pickle('encoder/encoder.pkl'))
    return load_pickle('algo/RandomForest.pkl').predict_proba(X)[:, 1] * 100

def reasons(t):
    """Rule-based warning signs shown beside the model's score."""
    kind, amt = t['type'], float(t['amount'])
    old, new, dold, dnew = (float(t[c]) for c in COLS[2:])
    out = []
    if old > 0 and new == 0 and amt >= old * 0.99:
        out.append("Sender's account was emptied")
    if kind != 'CASH_IN' and amt > old:
        out.append("Amount is more than the sender's balance")
    if kind != 'CASH_IN' and abs(old - amt - new) > 1:
        out.append("Sender's balances do not add up")
    if kind in ('TRANSFER', 'CASH_OUT') and abs(dold + amt - dnew) > 1:
        out.append("Receiver's balance did not rise by the amount")
    if amt >= 200000:
        out.append('Large amount (2,00,000 or more)')
    return out

LEVELS = {'low': ('Low risk', 'No action needed.'),
          'review': ('Review', 'Check this transaction manually before approving.'),
          'high': ('High risk', 'Hold this transaction and verify it with the customer.')}

def level(p):
    """Below 30% is low, 30% to below 70% needs review, 70% or more is high."""
    return 'high' if p >= 70 else 'review' if p >= 30 else 'low'
