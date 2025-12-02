import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
import re

# ----------------------
# Imputation par modèle
# ----------------------
def imputer_par_model(df, target_col, predictors):
    df_model = df[predictors + [target_col]].copy()
    df_model = df_model.dropna(subset=predictors)

    train = df_model[df_model[target_col].notna()]
    test = df_model[df_model[target_col].isna()]

    if len(train) < 10 or len(test) == 0:
        return df[target_col]

    X_train = train[predictors]
    y_train = train[target_col]
    X_test = test[predictors]

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    predicted = model.predict(X_test)
    df.loc[test.index, target_col] = predicted
    return df[target_col]

# ----------------------
# Imputation des catégories
# ----------------------
def imputer_categorie_selon_unicite(df, columns, seuil_unicite=0.25):
    for col in columns:
        if df[col].isnull().any():
            n_unique = df[col].nunique(dropna=True)
            n_notna = df[col].notna().sum()
            unicite = n_unique / n_notna if n_notna > 0 else 1.0

            if unicite > seuil_unicite:
                df[col] = df[col].fillna('Inconnu')
                print(f"'{col}' : unicité {unicite:.2f} → remplie avec 'Inconnu'.")
            else:
                mode = df[col].mode(dropna=True)
                if not mode.empty:
                    df[col] = df[col].fillna(mode[0])
                    print(f"'{col}' : imputée avec la valeur la plus fréquente : '{mode[0]}'.")
                else:
                    df[col] = df[col].fillna('Inconnu')
                    print(f"'{col}' : pas de mode → remplie avec 'Inconnu'.")

# ----------------------
# Nettoyage spécifique pour colonnes année
# ----------------------
def nettoyer_colonnes_annees(df, colonnes_a_ignorer=None):
    if colonnes_a_ignorer is None:
        colonnes_a_ignorer = []

    pattern_annee = re.compile(r"\(?(\d{4})?\s*[–-]\s*(\d{4})?\)?")

    for col in df.columns:
        if col in colonnes_a_ignorer:
            continue

        if df[col].dtype == 'object':
            if df[col].str.contains(r'\d{4}', na=False).mean() > 0.5:
                cleaned = []
                debut_vals = []

                for val in df[col].astype(str):
                    match = pattern_annee.match(val.strip())
                    if match:
                        debut, _ = match.groups()
                        if debut:
                            debut_vals.append(int(debut))

                mediane_debut = int(np.median(debut_vals)) if debut_vals else 2000

                for val in df[col].astype(str):
                    match = pattern_annee.match(val.strip())
                    if match:
                        debut, fin = match.groups()
                        if not debut:
                            debut = str(mediane_debut)
                        if not fin:
                            fin = str(mediane_debut)
                        cleaned.append(f"({debut}–{fin})")
                    elif re.match(r'^\d{4}$', val.strip()):
                        cleaned.append(f"({val.strip()}–{val.strip()})")
                    else:
                        cleaned.append(np.nan)

                df[col] = cleaned

    return df

# ----------------------
# Fonction principale de traitement
# ----------------------
def traiter_valeurs_manquantes_generique(df, seuil_colonne_manquante=0.6):
    df = df.copy()

    # Identifier les colonnes pleines à exclure du nettoyage d'années
    colonnes_pleines = df.columns[df.notnull().mean() == 1.0].tolist()

    # 1. Nettoyer les colonnes contenant des années
    df = nettoyer_colonnes_annees(df, colonnes_a_ignorer=colonnes_pleines)

    # 2. Supprimer les colonnes trop manquantes
    taux_manquant = df.isnull().mean()
    colonnes_a_supprimer = taux_manquant[taux_manquant > seuil_colonne_manquante]
    if not colonnes_a_supprimer.empty:
        print(" Colonnes supprimées (> 60% de valeurs manquantes) :")
        print(colonnes_a_supprimer)
    df.drop(columns=colonnes_a_supprimer.index, inplace=True)

    # 3. Convertir certaines colonnes texte en dates
    for col in df.columns:
        if df[col].dtype == 'object':
            max_length = df[col].astype(str).map(len).max()
            contient_annee = df[col].str.contains(r'\d{4}', na=False).mean() > 0.5

            if max_length <= 10 and contient_annee:
                try:
                    convertie = pd.to_datetime(df[col], errors='coerce')
                    if convertie.notna().sum() / len(df) > 0.8:
                        df[col] = convertie
                except:
                    continue

    # 4. Imputation numérique
    numeriques = df.select_dtypes(include='number').columns.tolist()
    for col in numeriques:
        if df[col].isnull().any():
            predictors = [c for c in numeriques if c != col and not df[c].isnull().any()]
            if predictors:
                df[col] = imputer_par_model(df, col, predictors)
            else:
                df[col] = df[col].fillna(df[col].median())

    # 5. Imputation catégorielle
    categories = df.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()
    imputer_categorie_selon_unicite(df, categories)

    # 6. Déplacer la colonne 'price' à la fin si elle existe
    if 'price' in df.columns:
        colonnes = [col for col in df.columns if col != 'price'] + ['price']
        df = df[colonnes]

    return df

# ----------------------
# EXÉCUTION
# ----------------------
