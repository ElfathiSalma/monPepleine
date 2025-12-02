import pandas as pd
import numpy as np
import warnings
import pickle
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.svm import SVC, SVR
from sklearn.metrics import accuracy_score, r2_score

class AutoMLPreprocessor:
    def __init__(self, date_columns=None, correlation_threshold=0.05):
        self.target_column = None
        self.date_columns = date_columns
        self.correlation_threshold = correlation_threshold

    def detect_target_column(self, df):
        self.target_column = df.columns[-1]

    def detect_date_columns(self, df):
        date_cols = []
        for col in df.columns:
            if df[col].dtype == 'object':
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        pd.to_datetime(df[col], errors='raise')
                    date_cols.append(col)
                except:
                    continue
            elif np.issubdtype(df[col].dtype, np.datetime64):
                date_cols.append(col)
        return date_cols

    def split_date_columns(self, df, date_columns):
        df_copy = df.copy()
        for col in date_columns:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                df_copy[col] = pd.to_datetime(df_copy[col], errors='coerce')
            df_copy[f'{col}_year'] = df_copy[col].dt.year
            df_copy[f'{col}_month'] = df_copy[col].dt.month
            df_copy[f'{col}_day'] = df_copy[col].dt.day
            df_copy.drop(columns=[col], inplace=True)
        return df_copy

    def encode_categorical(self, df):
        df_copy = df.copy()
        for col in df_copy.select_dtypes(include=['object', 'category']).columns:
            le = LabelEncoder()
            try:
                df_copy[col] = le.fit_transform(df_copy[col].astype(str))
            except:
                pass
        return df_copy

    def drop_constant_columns(self, df, threshold=0.98):
        df_copy = df.copy()
        to_drop = []
        for col in df_copy.columns:
            top_freq = df_copy[col].value_counts(normalize=True, dropna=False).values[0]
            if top_freq >= threshold:
                to_drop.append(col)
        df_copy.drop(columns=to_drop, inplace=True)
        return df_copy

    def drop_low_correlation(self, df):
        df_clean = df.copy()
        if self.target_column not in df_clean.columns:
            raise KeyError(f"La colonne cible '{self.target_column}' n'est pas présente dans le DataFrame.")
        y = df_clean[self.target_column]
        if y.dtype == 'object' or y.dtype.name == 'category':
            y_encoded = LabelEncoder().fit_transform(y)
        else:
            y_encoded = y
        corr = df_clean.drop(columns=[self.target_column]).corrwith(pd.Series(y_encoded))
        low_corr_cols = corr[abs(corr) < self.correlation_threshold].index.tolist()
        df_clean.drop(columns=low_corr_cols, inplace=True)
        return df_clean

    def preprocess(self, df):
        df_copy = df.copy()
        if self.target_column is None:
            self.detect_target_column(df_copy)
        if self.date_columns is None:
            detected_dates = self.detect_date_columns(df_copy)
            self.date_columns = detected_dates
        df_dates = self.split_date_columns(df_copy, self.date_columns)
        df_encoded = self.encode_categorical(df_dates)
        df_cleaned = self.drop_constant_columns(df_encoded)
        df_filtered = self.drop_low_correlation(df_cleaned)
        X = df_filtered.drop(columns=self.target_column)
        y = df_filtered[self.target_column]
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        return X_train, X_test, y_train, y_test, self.target_column, X.columns.tolist()

def detect_task_type(y, seuil=10):
    n_unique = y.nunique()
    return 'classification' if n_unique <= seuil else 'regression'

def test_models(X_train, y_train, task_type):
    results = {}
    if task_type == 'classification':
        models = {
            'LogisticRegression': LogisticRegression(max_iter=1000, solver='liblinear'),
            'RandomForestClassifier': RandomForestClassifier(),
            'SVC': SVC()
        }
        scoring = accuracy_score
        for name, model in models.items():
            model.fit(X_train, y_train)
            y_pred = model.predict(X_train)
            score = scoring(y_train, y_pred)
            results[name] = (model, score)
    else:
        models = {
            'LinearRegression': LinearRegression(),
            'RandomForestRegressor': RandomForestRegressor(),
            'SVR': SVR()
        }
        for name, model in models.items():
            model.fit(X_train, y_train)
            y_pred = model.predict(X_train)
            r2 = r2_score(y_train, y_pred)
            results[name] = (model, r2)
    best_model_name = max(results, key=lambda k: results[k][1])
    return best_model_name, results[best_model_name][0]

def apply_grid_search(best_model_name, model, X_train, y_train, task_type):
    if task_type == 'classification':
        param_grid = {
            'LogisticRegression': {'C': [0.1, 1, 10], 'solver': ['liblinear', 'lbfgs']},
            'RandomForestClassifier': {'n_estimators': [50, 100], 'max_depth': [None, 10]},
            'SVC': {'C': [0.1, 1], 'kernel': ['linear', 'rbf']}
        }
        scoring = 'accuracy'
    else:
        param_grid = {
            'LinearRegression': {},
            'RandomForestRegressor': {'n_estimators': [50, 100], 'max_depth': [None, 10]},
            'SVR': {'C': [0.1, 1], 'kernel': ['linear', 'rbf']}
        }
        scoring = 'r2'
    grid = GridSearchCV(model, param_grid.get(best_model_name, {}), cv=5, scoring=scoring, n_jobs=-1, verbose=0)
    grid.fit(X_train, y_train)
    return grid.best_estimator_

def run_full_automl_pipeline(df):
    preprocessor = AutoMLPreprocessor()
    X_train, X_test, y_train, y_test, target_column, feature_columns = preprocessor.preprocess(df)
    task_type = detect_task_type(y_train)

    if task_type == 'classification':
        scaler = StandardScaler()
        X_train = scaler.fit_transform(X_train)
        X_test = scaler.transform(X_test)

    best_model_name, base_model = test_models(X_train, y_train, task_type)
    best_model = apply_grid_search(best_model_name, base_model, X_train, y_train, task_type)
    y_pred = best_model.predict(X_test)

    print("Modèle sauvegardé : best_model_fictif.pkl")
    print("Fichier best_model_code.py généré correctement.")

    # Sauvegarde du modèle avec les colonnes
    with open("best_model_fictif.pkl", "wb") as f:
        pickle.dump((best_model, feature_columns), f)

    # Création du code de prédiction avec des données en dur
    columns_list = ", ".join([f'"{col}"' for col in feature_columns])
    values_list = ", ".join(["0"] * len(feature_columns))  # Valeurs factices à modifier selon vos cas

    model_code = f'''import pickle
import pandas as pd

# Chargement du modèle
with open("best_model_fictif.pkl", "rb") as f:
    model, feature_columns = pickle.load(f)

# Exemple de données à prédire (remplacez les zéros par vos vraies valeurs)
# Colonnes attendues : {feature_columns}
values = [[{values_list}]]

# Crée un DataFrame avec les colonnes
df = pd.DataFrame(values, columns=feature_columns)

# Prédiction
y_pred = model.predict(df)
print("Prédiction :", y_pred)
'''

    with open("best_model_code.py", "w", encoding="utf-8") as f:
        f.write(model_code)
