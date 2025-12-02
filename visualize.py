import matplotlib.pyplot as plt
import seaborn as sns
import os
import uuid

def auto_plot_save(df, folder='static/plots'):
    os.makedirs(folder, exist_ok=True)
    plot_files = []

    numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns.tolist()

    for col in df.columns:
        plt.figure(figsize=(6, 4))
        plt.title(f"Colonne : {col}")

        unique_vals = df[col].nunique(dropna=True)
        dtype = df[col].dtype

        if unique_vals == 2:
            df[col].value_counts(dropna=False).plot(kind='barh', color='skyblue')
            plt.xlabel("Fréquence")
        elif dtype == 'object' or unique_vals < 10:
            df[col].value_counts(dropna=False).plot(kind='bar', color='orange')
            plt.ylabel("Fréquence")
        elif dtype in ['int64', 'float64'] and unique_vals < 15:
            df[col].value_counts(dropna=False).sort_index().plot(kind='bar', color='green')
            plt.ylabel("Fréquence")
        elif dtype in ['int64', 'float64']:
            df[col].plot(kind='hist', bins=10, edgecolor='black', color='skyblue')
            plt.xlabel("Valeurs")
            plt.ylabel("Fréquence")

        plt.tight_layout()
        filename = f"{uuid.uuid4().hex}_{col}.png"
        filepath = os.path.join(folder, filename)
        plt.savefig(filepath)
        plt.close()
        plot_files.append(filename)

    if len(numeric_cols) > 1:
        sns_plot = sns.pairplot(df[numeric_cols].dropna())
        plt.suptitle("Scatter matrix des colonnes numériques", y=1.02)
        filename = f"{uuid.uuid4().hex}_scatter_matrix.png"
        filepath = os.path.join(folder, filename)
        sns_plot.savefig(filepath)
        plt.close()
        plot_files.append(filename)

    return plot_files
