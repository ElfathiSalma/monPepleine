import pickle
import pandas as pd

# Chargement du modèle
with open("best_model_fictif.pkl", "rb") as f:
    model, feature_columns = pickle.load(f)

# Exemple de données à prédire (remplacez les zéros par vos vraies valeurs)
# Colonnes attendues : ['baseline value', 'accelerations', 'fetal_movement', 'uterine_contractions', 'light_decelerations', 'prolongued_decelerations', 'abnormal_short_term_variability', 'mean_value_of_short_term_variability', 'percentage_of_time_with_abnormal_long_term_variability', 'mean_value_of_long_term_variability', 'histogram_width', 'histogram_min', 'histogram_mode', 'histogram_mean', 'histogram_median', 'histogram_variance', 'histogram_tendency']
values = [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]]

# Crée un DataFrame avec les colonnes
df = pd.DataFrame(values, columns=feature_columns)

# Prédiction
y_pred = model.predict(df)
print("Prédiction :", y_pred)
