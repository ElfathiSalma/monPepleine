from scraping import scrap_to_csv
import os

url = "https://www.jumia.ma/laptops/"
output_path = "uploads/test_output.csv"

scrap_to_csv(url, output_path)

print("Fichiers dans uploads :", os.listdir("uploads"))
print("Fichier créé :", os.path.exists(output_path))
