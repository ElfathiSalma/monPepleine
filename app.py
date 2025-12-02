print("Démarrage de l'application Flask...")

from flask import Flask, render_template, request, send_file, abort, send_from_directory
import os
import uuid
import pandas as pd

from scraping import scrap_to_csv  # ta fonction scraping ici
from ml_model import run_full_automl_pipeline  # ta fonction ML ici
from preprocessing import traiter_valeurs_manquantes_generique  # ta fonction prétraitement ici
from visualize import auto_plot_save  # ta fonction de visualisation ici

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
PLOTS_FOLDER = 'static/plots'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PLOTS_FOLDER, exist_ok=True)

@app.route('/')
def home():
    return render_template("home.html")

@app.route('/csv')
def csv_page():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith('.csv')]
    return render_template("index.html", files=files)

@app.route('/scraping')
def scraping_page():
    return render_template("scraping.html")

@app.route('/index')
def index():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith('.csv')]
    print("Fichiers disponibles dans uploads :", files)
    return render_template('index.html', files=files)

@app.route('/process', methods=['POST'])
def process():
    url = request.form.get('link')
    if not url:
        return "Erreur : veuillez fournir une URL.", 400

    session_id = str(uuid.uuid4())
    output_csv = os.path.join(UPLOAD_FOLDER, f"scraped_{session_id}.csv")

    try:
        scrap_to_csv(url, output_csv)
    except Exception as e:
        return f"Erreur pendant le scraping : {e}", 500

    if not os.path.exists(output_csv):
        return f"Erreur : le fichier {output_csv} n'a pas été créé.", 500

    return send_file(
        output_csv,
        mimetype='text/csv',
        download_name='resultats_scraping.csv',
        as_attachment=True
    )

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    if not os.path.exists(filepath):
        abort(404)
    return send_file(
        filepath,
        mimetype='text/csv',
        download_name=filename,
        as_attachment=True
    )

@app.route('/preprocess', methods=['POST'])
def preprocess():
    file = request.files.get('csvfile')
    if not file:
        return "Aucun fichier CSV fourni", 400

    try:
        df = pd.read_csv(file)
        df_nettoye = traiter_valeurs_manquantes_generique(df)

        session_id = str(uuid.uuid4())
        output_csv = os.path.join(UPLOAD_FOLDER, f"preprocessed_{session_id}.csv")
        df_nettoye.to_csv(output_csv, index=False)

        return send_file(
            output_csv,
            mimetype='text/csv',
            download_name='fichier_pretraite.csv',
            as_attachment=True
        )
    except Exception as e:
        return f"Erreur pendant le prétraitement : {e}", 500

@app.route('/automl', methods=['POST'])
def run_automl():
    file = request.files.get('csvfile')
    if not file:
        return "Aucun fichier CSV fourni", 400

    try:
        df = pd.read_csv(file)
        df_nettoye = traiter_valeurs_manquantes_generique(df)
        run_full_automl_pipeline(df_nettoye)
        return send_file("best_model_code.py", as_attachment=True, download_name="modele_ml.py")
    except Exception as e:
        return f"Erreur pendant le traitement ML : {e}", 500

@app.route('/visualize', methods=['POST'])
def visualize():
    file = request.files.get('csvfile')
    if not file:
        return "Aucun fichier CSV fourni", 400

    try:
        df = pd.read_csv(file)
        plot_files = auto_plot_save(df, folder=PLOTS_FOLDER)
        return render_template('visualization.html', images=plot_files)
    except Exception as e:
        return f"Erreur pendant la visualisation : {e}", 500

@app.route('/pipeline', methods=['POST'])
def smart_pipeline():
    link = request.form.get('link')
    action = request.form.get('action')
    file = request.files.get('csvfile')

    try:
        action_clean = (action or "").strip().lower()

        if action_clean == "scraping":
            if not link:
                return "Erreur : aucun lien fourni pour le scraping", 400
            session_id = str(uuid.uuid4())
            output_csv = os.path.join(UPLOAD_FOLDER, f"scraped_{session_id}.csv")
            scrap_to_csv(link, output_csv)

            if not os.path.exists(output_csv):
                return f"Erreur : le fichier {output_csv} n'a pas été créé", 500

            return send_file(
                output_csv,
                mimetype='text/csv',
                download_name='resultats_scraping.csv',
                as_attachment=True
            )

        elif link:
            session_id = str(uuid.uuid4())
            scraped_path = os.path.join(UPLOAD_FOLDER, f"scraped_{session_id}.csv")
            scrap_to_csv(link, scraped_path)
            df = pd.read_csv(scraped_path)
        elif file:
            df = pd.read_csv(file)
        else:
            return "Erreur : ni fichier ni lien fourni", 400

        df_nettoye = traiter_valeurs_manquantes_generique(df)

        if action_clean == "automl":
            run_full_automl_pipeline(df_nettoye)
            return send_file("best_model_code.py", as_attachment=True, download_name="modele_ml.py")

        elif action_clean == "visualize":
            plot_files = auto_plot_save(df_nettoye, folder=PLOTS_FOLDER)
            return render_template("visualization.html", images=plot_files)

        elif action_clean == "preprocess":
            session_id = str(uuid.uuid4())
            output_csv = os.path.join(UPLOAD_FOLDER, f"preprocessed_{session_id}.csv")
            df_nettoye.to_csv(output_csv, index=False)
            return send_file(
                output_csv,
                mimetype='text/csv',
                download_name='fichier_pretraite.csv',
                as_attachment=True
            )

        else:
            return "Action non reconnue", 400

    except Exception as e:
        return f"Erreur dans la pipeline : {e}", 500

@app.route('/static/plots/<filename>')
def send_plot(filename):
    return send_from_directory(PLOTS_FOLDER, filename)

if __name__ == '__main__':
    print("Démarrage de l'application Flask...")
    app.run(debug=True)
