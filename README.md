# MonVoyage - Collecte automatisee de donnees web

> SAE 3.VCOD.01 - BUT Science des Donnees, parcours VCOD | IUT de Lille | Janvier 2026

Application Python de planification de voyages personnalises par collecte automatisee de donnees web (APIs + scraping).

## Objectif

L'utilisateur saisit une **ville**, un **nombre de jours** et un **nombre de personnes**. L'application collecte automatiquement :
- Meteo et previsions
- Hotels disponibles
- Restaurants
- Attractions touristiques
- Informations de transport

Et genere en sortie :
- Un programme journalier detaille
- Une estimation du budget par categorie
- Une carte interactive (Folium)

## Structure

```
monvoyage.py                         # Module principal - toutes les classes POO
NOTEBOOK_MONVOYAGE.ipynb             # Demonstration complete avec exemples Paris
DEMONSTRATION_PROGRAMME_LOKOUN-KRIS.html  # Export HTML de la demonstration
DIAGRAMME DES CLASSES.png            # Diagramme UML (conception)
COLLECTE_DES _DONNEES.xlsx           # Tableau recapitulatif des sources de donnees
SAE PYTHON S3.pdf                    # Sujet de la SAE
data/                                # Donnees collectees (CSV)
  paris_hotels.csv
  paris_restaurants.csv
  paris_attractions.csv
  paris_meteo.csv
  paris_budget.csv
```

## Technologies

| Categorie | Outils |
|-----------|--------|
| Langage | Python 3 |
| Paradigme | POO (6 classes : Voyage, Ville, Hotel, Restaurant, Attraction, Transport) |
| Collecte | `requests`, `BeautifulSoup` |
| Analyse | `pandas` |
| Visualisation | `folium`, `matplotlib`, `seaborn` |
| Notebook | `jupyter` |

## Lancer la demonstration

```bash
pip install requests beautifulsoup4 pandas folium matplotlib seaborn jupyter
jupyter notebook NOTEBOOK_MONVOYAGE.ipynb
```

## Architecture POO

```
Voyage
 |- Ville (infos generales + coordonnees GPS)
 |- Hotel (disponibilites, prix, notes)
 |- Restaurant (cuisine, horaires, budget)
 |- Attraction (categorie, duree, tarif)
 |- Transport (mode, duree, prix)
```

## Auteur

**Kris LOKOUN** - BUT Science des Donnees, IUT de Lille
