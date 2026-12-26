"""Train educational models and export portable pure-Python inference data.
Run on Windows/Linux desktop: python train_model.py
The Android/Windows app itself does not require scikit-learn at runtime.
"""
from pathlib import Path
import json, urllib.request
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

ROOT=Path(__file__).resolve().parent
MODEL_DIR=ROOT/"models"; MODEL_DIR.mkdir(exist_ok=True)
URL="https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.cleveland.data"
COLUMNS=["age","sex","cp","trestbps","chol","fbs","restecg","thalach","exang","oldpeak","slope","ca","thal","target"]
FEATURES=COLUMNS[:-1]

def dataset():
    p=ROOT/"heart.csv"
    if not p.exists():
        print("Downloading the UCI Cleveland processed dataset...")
        urllib.request.urlretrieve(URL,p)
    df=pd.read_csv(p,names=COLUMNS,na_values="?")
    for c in COLUMNS: df[c]=pd.to_numeric(df[c],errors="coerce")
    df=df.dropna(subset=["target"])
    df["target"]=(df["target"]>0).astype(int)
    return df

def main():
    df=dataset()
    X,y=df[FEATURES],df["target"]
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
    prep=Pipeline([("imputer",SimpleImputer(strategy="median")),("scaler",StandardScaler())])
    a=prep.fit_transform(Xtr); b=prep.transform(Xte)
    lr=LogisticRegression(max_iter=1500,class_weight="balanced").fit(a,ytr)
    rf=RandomForestClassifier(n_estimators=100,max_depth=5,random_state=42,class_weight="balanced").fit(a,ytr)
    models={}
    models["Logistic Regression"]={"intercept":float(lr.intercept_[0]),"coefficients":[float(v) for v in lr.coef_[0]]}
    trees=[]
    for estimator in rf.estimators_:
        t=estimator.tree_
        trees.append({
            "left":t.children_left.astype(int).tolist(),
            "right":t.children_right.astype(int).tolist(),
            "feature":t.feature.astype(int).tolist(),
            "threshold":t.threshold.astype(float).tolist(),
            "value":[[float(x) for x in row[0]] for row in t.value]
        })
    models["Random Forest"]={"trees":trees}
    metrics={}
    for name, probs in [
        ("Logistic Regression",lr.predict_proba(b)[:,1]),
        ("Random Forest",rf.predict_proba(b)[:,1])
    ]:
        pred=(probs>=.5).astype(int)
        metrics[name]={
            "accuracy":float(accuracy_score(yte,pred)),
            "precision":float(precision_score(yte,pred,zero_division=0)),
            "recall":float(recall_score(yte,pred,zero_division=0)),
            "f1":float(f1_score(yte,pred,zero_division=0)),
            "roc_auc":float(roc_auc_score(yte,probs))
        }
    bundle={
        "dataset":"UCI Cleveland processed heart disease dataset",
        "features":FEATURES,
        "imputer_medians":[float(x) for x in prep.named_steps["imputer"].statistics_],
        "scaler_mean":[float(x) for x in prep.named_steps["scaler"].mean_],
        "scaler_scale":[float(x) for x in prep.named_steps["scaler"].scale_],
        "models":models,"metrics":metrics,
        "notice":"Educational dataset classification only; not clinically validated."
    }
    (MODEL_DIR/"model_bundle.json").write_text(json.dumps(bundle),encoding="utf-8")
    print("Exported models/model_bundle.json")
    print("Metrics:",json.dumps(metrics,indent=2))
    print("Copy this models folder into the app project before building the Android APK.")

if __name__=="__main__": main()
