"""
SAE 3-01 : Application MonVoyage
Module principal 


Auteur : LOKOUN Kris
Date : Janvier 2026
"""

import requests
import json
import csv
import os
import unicodedata
from datetime import datetime, timedelta
import folium
from folium import plugins
from urllib.parse import quote


# --- Classe Ville ---
class Ville:
    """Gestion des villes avec coordonnees GPS"""
    
    def __init__(self, nom_ville):
        self._nom_ville = nom_ville
        self._latitude = None  # Latitude GPS (nord-sud)
        self._longitude = None  # Longitude GPS (est-ouest)
        self._sud = None  # Coordonnees de la bounding box
        self._nord = None
        self._ouest = None
        self._est = None
        self._description = None  # Description courte de la ville
        self._presentation = None  # Texte complet depuis Wikipedia
    
    # Getters et Setters
    def get_nom_ville(self):
        return self._nom_ville
    
    def set_nom_ville(self, nom):
        self._nom_ville = nom
    
    nom_ville = property(get_nom_ville, set_nom_ville)
    
    def get_latitude(self):
        return self._latitude
    
    latitude = property(get_latitude)
    
    def get_longitude(self):
        return self._longitude
    
    longitude = property(get_longitude)
    
    def get_description(self):
        return self._description
    
    description = property(get_description)
    
    def recuperer_coordonnees(self):
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": self._nom_ville,
            "format": "json",
            "limit": 1
        }
        headers = {"User-Agent": "MonVoyageApp/1.0"}
        
        try:
            reponse = requests.get(url, params=params, headers=headers, timeout=10)
            reponse.raise_for_status()
            donnees = reponse.json()
            
            if donnees:
                # Stockage des coordonnees GPS
                self._latitude = float(donnees[0]["lat"])
                self._longitude = float(donnees[0]["lon"])
                # Bounding box pour la zone complete
                bbox = donnees[0]["boundingbox"]
                self._sud = float(bbox[0])
                self._nord = float(bbox[1])
                self._ouest = float(bbox[2])
                self._est = float(bbox[3])
                return True
            return False
        except (requests.RequestException, KeyError, ValueError) as e:
            print(f"Erreur recuperation coordonnees: {e}")
            return False
    
    def recuperer_description(self):
        """Recupere une courte description et un extrait de Wikipedia pour la ville."""
        url = f"https://fr.wikipedia.org/api/rest_v1/page/summary/{quote(self._nom_ville)}"
        headers = {"User-Agent": "MonVoyageApp/1.0"}  # Obligatoire pour Wikipedia

        try:
            reponse = requests.get(url, timeout=10, headers=headers)
            if reponse.status_code == 200:
                donnees = reponse.json()
                self._description = donnees.get("description", "")
                self._presentation = donnees.get("extract", "")
                return True
            elif reponse.status_code == 404:
                print(f"Page Wikipedia non trouvee pour '{self._nom_ville}'")
            else:
                print(f"Erreur HTTP {reponse.status_code} pour '{self._nom_ville}'")
            return False
        except requests.RequestException as e:
            print(f"Erreur recuperation description: {e}")
            return False


    
    def est_initialisee(self):
        return self._latitude is not None and self._longitude is not None
    
    def __str__(self):
        return f"Ville: {self._nom_ville} ({self._latitude}, {self._longitude})"


# --- Classe Utilisateur ---
class Utilisateur:
    
    def __init__(self, nom, prenom, budget=1000.0):
        self._nom = nom
        self._prenom = prenom
        self._budget = budget
    
    def get_nom(self):
        return self._nom
    
    def set_nom(self, nom):
        self._nom = nom
    
    nom = property(get_nom, set_nom)
    
    def get_prenom(self):
        return self._prenom
    
    def set_prenom(self, prenom):
        self._prenom = prenom
    
    prenom = property(get_prenom, set_prenom)
    
    def get_budget(self):
        return self._budget
    
    def set_budget(self, budget):
        if budget < 0:
            raise ValueError("Budget ne peut pas etre negatif")
        self._budget = budget
    
    budget = property(get_budget, set_budget)
    
    def get_nom_complet(self):
        return f"{self._prenom} {self._nom}"
    
    def __str__(self):
        return f"{self.get_nom_complet()} (Budget: {self._budget}€)"


# --- Classe Transport ---
class Transport:
    
    def __init__(self, type_transport, ville_depart, ville_arrivee, prix_aller=0, prix_retour=0, api_key=None):
        self._type_transport = type_transport  # train, avion, bus, voiture
        self._ville_depart = ville_depart
        self._ville_arrivee = ville_arrivee
        self._prix_aller = prix_aller
        self._prix_retour = prix_retour
        self._distance_km = None
        self._duree_min = None
        self._api_key = api_key
    
    def get_type_transport(self):
        return self._type_transport
    
    type_transport = property(get_type_transport)
    
    def get_distance(self):
        return self._distance_km
    
    distance = property(get_distance)
    
    def get_duree(self):
        return self._duree_min
    
    duree = property(get_duree)
    
    def calculer_distance_duree(self):
        if isinstance(self._ville_depart, str):
            print("Villes doivent etre des objets Ville initialises")
            return False
        
        mode_mapping = {
            "voiture": "driving-car",
            "velo": "cycling-regular",
            "marche": "foot-walking"
        }
        mode = mode_mapping.get(self._type_transport.lower(), "driving-car")
        
        self._distance_km, self._duree_min = calculer_distance_duree(
            self._ville_depart, self._ville_arrivee, mode, self._api_key
        )
        return True
    
    def estimer_prix(self):
        if self._distance_km is None:
            self.calculer_distance_duree()
        
        if self._distance_km:
            prix_aller = estimer_prix_transport(self._distance_km, self._type_transport)
            self._prix_aller = prix_aller
            self._prix_retour = prix_aller  # Meme prix pour le retour
            print(f"Prix estime {self._type_transport}: {self.get_prix_total()}€ (aller-retour)")
            return True
        return False
    
    def get_prix_total(self):
        return self._prix_aller + self._prix_retour
    
    prix_total = property(get_prix_total)
    
    def __str__(self):
        info = f"Transport: {self._type_transport} de "
        if isinstance(self._ville_depart, str):
            info += f"{self._ville_depart} à {self._ville_arrivee}"
        else:
            info += f"{self._ville_depart.nom_ville} à {self._ville_arrivee.nom_ville}"
        
        if self._distance_km:
            info += f" ({self._distance_km} km, {self._duree_min:.0f} min)"
        info += f" - {self.get_prix_total()}€"
        return info


# --- Classe Hotel ---

class Hotel:
    
    def __init__(self, osm_id, nom, latitude, longitude, stars=None):
        self._osm_id = osm_id
        self._nom = nom
        self._latitude = latitude
        self._longitude = longitude
        self._stars = stars
        self._prix_estime = None
    
    def get_nom(self):
        return self._nom
    
    nom = property(get_nom)
    
    def get_latitude(self):
        return self._latitude
    
    latitude = property(get_latitude)
    
    def get_longitude(self):
        return self._longitude
    
    longitude = property(get_longitude)
    
    def get_stars(self):
        return self._stars
    
    stars = property(get_stars)
    
    def estimer_prix(self):
        if self._stars == 1:
            self._prix_estime = 50
        elif self._stars == 2:
            self._prix_estime = 75
        elif self._stars == 3:
            self._prix_estime = 110
        elif self._stars == 4:
            self._prix_estime = 160
        elif self._stars == 5:
            self._prix_estime = 300
        else:
            self._prix_estime = 80  # prix par defaut
        return self._prix_estime
    
    def get_prix_estime(self):
        if self._prix_estime is None:
            self.estimer_prix()
        return self._prix_estime
    
    prix_estime = property(get_prix_estime)
    
    def __str__(self):
        return f"Hotel: {self._nom} ({self._stars}*)"


# --- Classe Restaurant ---

class Restaurant:
    
    def __init__(self, osm_id, nom, type_lieu, latitude, longitude, cuisine=None):
        self._osm_id = osm_id
        self._nom = nom
        self._type_lieu = type_lieu  # restaurant, fast_food, cafe
        self._latitude = latitude
        self._longitude = longitude
        self._cuisine = cuisine
        self._prix_estime = None
    
    def get_nom(self):
        return self._nom
    
    nom = property(get_nom)
    
    def get_type_lieu(self):
        return self._type_lieu
    
    type_lieu = property(get_type_lieu)
    
    def get_latitude(self):
        return self._latitude
    
    latitude = property(get_latitude)
    
    def get_longitude(self):
        return self._longitude
    
    longitude = property(get_longitude)
    
    def estimer_prix(self):
        if self._type_lieu == "fast_food":
            self._prix_estime = 10
        elif self._type_lieu == "cafe":
            self._prix_estime = 8
        else:  # restaurant
            self._prix_estime = 25
        return self._prix_estime
    
    def get_prix_estime(self):
        if self._prix_estime is None:
            self.estimer_prix()
        return self._prix_estime
    
    prix_estime = property(get_prix_estime)
    
    def __str__(self):
        return f"Restaurant: {self._nom} ({self._type_lieu})"


# --- Classe Attraction ---

class Attraction:
    
    def __init__(self, osm_id, nom, type_lieu, latitude, longitude, fee=None):
        self._osm_id = osm_id
        self._nom = nom
        self._type_lieu = type_lieu  # museum, attraction, monument
        self._latitude = latitude
        self._longitude = longitude
        self._fee = fee  # yes/no
        self._prix_estime = None
    
    def get_nom(self):
        return self._nom
    
    nom = property(get_nom)
    
    def get_type_lieu(self):
        return self._type_lieu
    
    type_lieu = property(get_type_lieu)
    
    def get_latitude(self):
        return self._latitude
    
    latitude = property(get_latitude)
    
    def get_longitude(self):
        return self._longitude
    
    longitude = property(get_longitude)
    
    def est_payant(self):
        return self._fee in ["yes", "entry", "admission"]
    
    def estimer_prix(self):
        if self.est_payant():
            self._prix_estime = 12  # prix moyen
        else:
            self._prix_estime = 0
        return self._prix_estime
    
    def get_prix_estime(self):
        if self._prix_estime is None:
            self.estimer_prix()
        return self._prix_estime
    
    prix_estime = property(get_prix_estime)
    
    def __str__(self):
        payant = "Payant" if self.est_payant() else "Gratuit"
        return f"Attraction: {self._nom} ({self._type_lieu}) - {payant}"


# --- Classe MeteoJour ---

class MeteoJour:
    
    def __init__(self, date, temp_min, temp_max, precipitation):
        self._date = date
        self._temp_min = temp_min
        self._temp_max = temp_max
        self._precipitation = precipitation
    
    def get_date(self):
        return self._date
    
    date = property(get_date)
    
    def get_temp_min(self):
        return self._temp_min
    
    temp_min = property(get_temp_min)
    
    def get_temp_max(self):
        return self._temp_max
    
    temp_max = property(get_temp_max)
    
    def get_precipitation(self):
        return self._precipitation
    
    precipitation = property(get_precipitation)
    
    def __str__(self):
        return f"{self._date}: {self._temp_min}°C / {self._temp_max}°C, Pluie: {self._precipitation}mm"


# --- Classe SoleilJour (levers / couchers de soleil) ---

class SoleilJour:
    
    def __init__(self, date, lever_utc, coucher_utc, duree_seconde):
        self._date = date
        self._lever_utc = lever_utc
        self._coucher_utc = coucher_utc
        self._duree_seconde = duree_seconde
    
    def get_date(self):
        return self._date
    
    date = property(get_date)
    
    def get_lever_utc(self):
        return self._lever_utc
    
    lever_utc = property(get_lever_utc)
    
    def get_coucher_utc(self):
        return self._coucher_utc
    
    coucher_utc = property(get_coucher_utc)
    
    def get_duree_heures(self):
        if self._duree_seconde is None:
            return None
        return round(self._duree_seconde / 3600, 2)
    
    duree_heures = property(get_duree_heures)
    
    def __str__(self):
        return f"{self._date}: jour d'environ {self.get_duree_heures()} h de lumiere"


# --- Classe JourProgramme ---

class JourProgramme:
    
    def __init__(self, numero, date):
        self._numero = numero
        self._date = date
        self._hotel = None
        self._restaurants = []
        self._attractions = []
        self._activites = []
    
    def get_numero(self):
        return self._numero
    
    numero = property(get_numero)
    
    def get_date(self):
        return self._date
    
    date = property(get_date)
    
    def set_hotel(self, hotel):
        self._hotel = hotel
    
    def get_hotel(self):
        return self._hotel
    
    hotel = property(get_hotel, set_hotel)
    
    def ajouter_restaurant(self, restaurant):
        self._restaurants.append(restaurant)
    
    def ajouter_attraction(self, attraction):
        self._attractions.append(attraction)
    
    def ajouter_activite(self, activite):
        self._activites.append(activite)
    
    def get_restaurants(self):
        return self._restaurants
    
    restaurants = property(get_restaurants)
    
    def get_attractions(self):
        return self._attractions
    
    attractions = property(get_attractions)
    
    def __str__(self):
        return f"Jour {self._numero} ({self._date}): {len(self._restaurants)} restaurants, {len(self._attractions)} attractions"


# --- Classe Programme ---

class Programme:
    
    def __init__(self, date_debut, nb_jours):
        self._date_debut = date_debut
        self._nb_jours = nb_jours
        self._jours = []
        
        # Créer les jours
        debut = datetime.strptime(date_debut, "%Y-%m-%d")
        for i in range(nb_jours):
            date_jour = debut + timedelta(days=i)
            jour = JourProgramme(i+1, date_jour.strftime("%Y-%m-%d"))
            self._jours.append(jour)
    
    def get_jours(self):
        return self._jours
    
    jours = property(get_jours)
    
    def get_jour(self, num):
        for jour in self._jours:
            if jour.numero == num:
                return jour
        return None
    
    def __str__(self):
        return f"Programme de {self._nb_jours} jours (du {self._date_debut})"


# --- Classe Budget ---

class Budget:
    
    def __init__(self):
        self._transport = 0
        self._hebergement = 0
        self._restauration = 0
        self._activites = 0
        self._total = 0
    
    def calculer(self, transport, programme, nb_personnes=2):
        # Transport
        if transport:
            self._transport = transport.get_prix_total() * nb_personnes
        
        # Hébergement et restauration par jour
        cout_hebergement_total = 0
        cout_restauration_total = 0
        cout_activites_total = 0
        
        for jour in programme.get_jours():
            # Hotel
            if jour.hotel:
                cout_hebergement_total += jour.hotel.get_prix_estime()
            
            # Restaurants (3 repas par jour)
            if len(jour.restaurants) > 0:
                # Prendre les premiers restaurants ou estimer
                for resto in jour.restaurants[:3]:
                    cout_restauration_total += resto.get_prix_estime() * nb_personnes
            else:
                # Estimation si pas de restaurant spécifique
                cout_restauration_total += 25 * 3 * nb_personnes  # 3 repas/jour
            
            # Attractions
            for attraction in jour.attractions:
                cout_activites_total += attraction.get_prix_estime() * nb_personnes
        
        self._hebergement = cout_hebergement_total
        self._restauration = cout_restauration_total
        self._activites = cout_activites_total
        self._total = self._transport + self._hebergement + self._restauration + self._activites
        
        return self._total
    
    def get_transport(self):
        return self._transport
    
    transport_cout = property(get_transport)
    
    def get_hebergement(self):
        return self._hebergement
    
    hebergement = property(get_hebergement)
    
    def get_restauration(self):
        return self._restauration
    
    restauration = property(get_restauration)
    
    def get_activites(self):
        return self._activites
    
    activites = property(get_activites)
    
    def get_total(self):
        return self._total
    
    total = property(get_total)
    
    def afficher(self):
        print("\n" + "="*50)
        print("BUDGET ESTIME")
        print("="*50)
        print(f"Transport:     {self._transport:>10.2f} €")
        print(f"Hébergement:   {self._hebergement:>10.2f} €")
        print(f"Restauration:  {self._restauration:>10.2f} €")
        print(f"Activités:     {self._activites:>10.2f} €")
        print("-"*50)
        print(f"TOTAL:         {self._total:>10.2f} €")
        print("="*50)
    
    def exporter_csv(self, fichier):
        with open(fichier, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Categorie", "Montant (EUR)"])
            writer.writerow(["Transport", self._transport])
            writer.writerow(["Hebergement", self._hebergement])
            writer.writerow(["Restauration", self._restauration])
            writer.writerow(["Activites", self._activites])
            writer.writerow(["TOTAL", self._total])


# --- Classe Voyage ---

class Voyage:
    
    def __init__(self, utilisateur, ville, date_debut, nb_jours, nb_personnes=2):
        self._utilisateur = utilisateur
        self._ville = ville
        self._date_debut = date_debut
        self._nb_jours = nb_jours
        self._nb_personnes = nb_personnes
        self._transport = None
        self._programme = None
        self._budget = None
        self._hotels = []
        self._restaurants = []
        self._attractions = []
        self._meteo = []
        self._soleil = []
    
    def get_utilisateur(self):
        return self._utilisateur
    
    utilisateur = property(get_utilisateur)
    
    def get_ville(self):
        return self._ville
    
    ville = property(get_ville)
    
    def get_nb_personnes(self):
        return self._nb_personnes
    
    nb_personnes = property(get_nb_personnes)
    
    def set_transport(self, transport):
        self._transport = transport
    
    def get_transport(self):
        return self._transport
    
    transport = property(get_transport, set_transport)
    
    def creer_programme(self):
        self._programme = Programme(self._date_debut, self._nb_jours)
        return self._programme
    
    def get_programme(self):
        return self._programme
    
    programme = property(get_programme)
    
    def calculer_budget(self):
        if self._programme is None:
            self.creer_programme()
        
        self._budget = Budget()
        self._budget.calculer(self._transport, self._programme, self._nb_personnes)
        return self._budget
    
    def get_budget(self):
        return self._budget
    
    budget = property(get_budget)
    
    def ajouter_hotel(self, hotel):
        self._hotels.append(hotel)
    
    def ajouter_restaurant(self, restaurant):
        self._restaurants.append(restaurant)
    
    def ajouter_attraction(self, attraction):
        self._attractions.append(attraction)
    
    def ajouter_meteo(self, meteo_jour):
        self._meteo.append(meteo_jour)
    
    def ajouter_soleil(self, soleil_jour):
        self._soleil.append(soleil_jour)
    
    def get_hotels(self):
        return self._hotels
    
    hotels = property(get_hotels)
    
    def get_restaurants(self):
        return self._restaurants
    
    restaurants = property(get_restaurants)
    
    def get_attractions(self):
        return self._attractions
    
    attractions = property(get_attractions)
    
    def get_meteo(self):
        return self._meteo
    
    meteo = property(get_meteo)

    def get_soleil(self):
        return self._soleil
    
    soleil = property(get_soleil)
    
    def generer_programme_automatique(self):
        """Cree un programme journalier simple a partir des hotels / restaurants / attractions disponibles."""
        if self._programme is None:
            self.creer_programme()
        jours = self._programme.jours
        if not jours:
            return

        # Choix d'un hotel "principal" : le mieux note puis le moins cher
        if self._hotels:
            hotels_ordonnes = sorted(
                self._hotels,
                key=lambda h: (-(h.stars or 0), h.prix_estime)
            )
            hotel_principal = hotels_ordonnes[0]
            for jour in jours:
                jour.hotel = hotel_principal

        # Repartition simple des restaurants (max 3 / jour)
        if self._restaurants:
            idx = 0
            for jour in jours:
                for _ in range(3):
                    if idx >= len(self._restaurants):
                        break
                    jour.ajouter_restaurant(self._restaurants[idx])
                    idx += 1

        # Repartition simple des attractions (max 2 / jour)
        if self._attractions:
            idx = 0
            for jour in jours:
                for _ in range(2):
                    if idx >= len(self._attractions):
                        break
                    jour.ajouter_attraction(self._attractions[idx])
                    idx += 1

    def __str__(self):
        return f"Voyage à {self._ville.nom_ville} pour {self._nb_personnes} personne(s) - {self._nb_jours} jours"


# --- Classe ComparateurDestinations ---

class ComparateurDestinations:
    
    def __init__(self):
        self._voyages = []
    
    def ajouter_voyage(self, voyage):
        self._voyages.append(voyage)
    
    def get_voyages(self):
        return self._voyages
    
    voyages = property(get_voyages)
    
    def comparer(self):
        if len(self._voyages) < 2:
            print("Au moins 2 voyages necessaires pour comparaison")
            return None
        
        comparaison = []
        
        for voyage in self._voyages:
            if voyage.budget:
                info = {
                    'ville': voyage.ville.nom_ville,
                    'nb_jours': voyage._nb_jours,
                    'nb_personnes': voyage.nb_personnes,
                    'budget_transport': voyage.budget.transport_cout,
                    'budget_hebergement': voyage.budget.hebergement,
                    'budget_restauration': voyage.budget.restauration,
                    'budget_activites': voyage.budget.activites,
                    'budget_total': voyage.budget.total,
                    'nb_hotels': len(voyage.hotels),
                    'nb_restaurants': len(voyage.restaurants),
                    'nb_attractions': len(voyage.attractions),
                    'cout_par_jour': voyage.budget.total / voyage._nb_jours if voyage._nb_jours > 0 else 0,
                    'cout_par_personne': voyage.budget.total / voyage.nb_personnes if voyage.nb_personnes > 0 else 0
                }
                comparaison.append(info)
        
        return comparaison
    
    def meilleur_rapport_qualite_prix(self):
        comparaison = self.comparer()
        if not comparaison:
            return None
        
        # Calculer un score (nombre POI / budget)
        for info in comparaison:
            nb_poi = info['nb_hotels'] + info['nb_restaurants'] + info['nb_attractions']
            info['score'] = nb_poi / info['budget_total'] if info['budget_total'] > 0 else 0
        
        # Trier par score decroissant
        comparaison_triee = sorted(comparaison, key=lambda x: x['score'], reverse=True)
        return comparaison_triee[0] if comparaison_triee else None
    
    def destination_moins_chere(self):
        comparaison = self.comparer()
        if not comparaison:
            return None
        
        return min(comparaison, key=lambda x: x['budget_total'])
    
    def __str__(self):
        return f"Comparateur avec {len(self._voyages)} destinations"


# --- Fonctions de collecte ---

def collecter_hotels(ville, limite=20):
    """Collecte hotels via Overpass API"""
    if not ville.est_initialisee():
        print("Ville non initialisee")
        return []
    
    lat = ville.get_latitude()
    lon = ville.get_longitude()
    
    query = f"""
    [out:json][timeout:60];
    (
      node["tourism"="hotel"](around:5000,{lat},{lon});
      way["tourism"="hotel"](around:5000,{lat},{lon});
    );
    out body {limite};
    """
    
    url = "https://overpass-api.de/api/interpreter"
    
    try:
        reponse = requests.get(url, params={"data": query}, timeout=60)
        reponse.raise_for_status()
        donnees = reponse.json()
        
        hotels = []
        for element in donnees.get("elements", []):
            tags = element.get("tags", {})
            nom = tags.get("name", "Hotel sans nom")
            
            if "lat" in element and "lon" in element:
                lat_h = element["lat"]
                lon_h = element["lon"]
            elif "center" in element:
                lat_h = element["center"]["lat"]
                lon_h = element["center"]["lon"]
            else:
                continue
            
            stars = tags.get("stars")
            if stars:
                try:
                    stars = int(stars)
                except:
                    stars = None
            
            hotel = Hotel(element["id"], nom, lat_h, lon_h, stars)
            hotels.append(hotel)
        
        print(f"Hotels collectes: {len(hotels)}")
        return hotels
    
    except requests.RequestException as e:
        print(f"Erreur collecte hotels: {e}")
        return []


def collecter_restaurants(ville, limite=30):
    if not ville.est_initialisee():
        print("Ville non initialisee")
        return []
    
    lat = ville.get_latitude()
    lon = ville.get_longitude()
    
    query = f"""
    [out:json][timeout:60];
    (
      node["amenity"="restaurant"](around:5000,{lat},{lon});
      node["amenity"="fast_food"](around:5000,{lat},{lon});
      node["amenity"="cafe"](around:5000,{lat},{lon});
    );
    out body {limite};
    """
    
    url = "https://overpass-api.de/api/interpreter"
    
    try:
        reponse = requests.get(url, params={"data": query}, timeout=60)
        reponse.raise_for_status()
        donnees = reponse.json()
        
        restaurants = []
        for element in donnees.get("elements", []):
            tags = element.get("tags", {})
            nom = tags.get("name", "Restaurant sans nom")
            type_lieu = tags.get("amenity", "restaurant")
            cuisine = tags.get("cuisine", "Non specifie")
            
            lat_resto = element.get("lat")
            lon_resto = element.get("lon")
            
            if lat_resto and lon_resto:
                resto = Restaurant(element["id"], nom, type_lieu, lat_resto, lon_resto, cuisine)
                restaurants.append(resto)
        
        print(f"Restaurants collectes: {len(restaurants)}")
        return restaurants
    
    except requests.RequestException as e:
        print(f"Erreur collecte restaurants: {e}")
        return []


def collecter_attractions(ville, limite=25):
    if not ville.est_initialisee():
        print("Ville non initialisee")
        return []
    
    lat = ville.get_latitude()
    lon = ville.get_longitude()
    
    query = f"""
    [out:json][timeout:60];
    (
      node["tourism"="museum"](around:5000,{lat},{lon});
      node["tourism"="attraction"](around:5000,{lat},{lon});
      node["historic"="monument"](around:5000,{lat},{lon});
      node["leisure"="park"](around:5000,{lat},{lon});
    );
    out body {limite};
    """
    
    url = "https://overpass-api.de/api/interpreter"
    
    try:
        reponse = requests.get(url, params={"data": query}, timeout=60)
        reponse.raise_for_status()
        donnees = reponse.json()
        
        attractions = []
        for element in donnees.get("elements", []):
            tags = element.get("tags", {})
            nom = tags.get("name", "Attraction sans nom")
            
            # Type
            type_lieu = tags.get("tourism") or tags.get("historic") or tags.get("leisure", "attraction")
            
            # Prix
            fee = tags.get("fee", "no")
            
            lat_attr = element.get("lat")
            lon_attr = element.get("lon")
            
            if lat_attr and lon_attr:
                attr = Attraction(element["id"], nom, type_lieu, lat_attr, lon_attr, fee)
                attractions.append(attr)
        
        print(f"Attractions collectees: {len(attractions)}")
        return attractions
    
    except requests.RequestException as e:
        print(f"Erreur collecte attractions: {e}")
        return []


def collecter_meteo(ville, nb_jours=7):
    if not ville.est_initialisee():
        print("Ville non initialisee")
        return []
    
    lat = ville.get_latitude()
    lon = ville.get_longitude()
    
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum",
        "forecast_days": nb_jours,
        "timezone": "Europe/Paris"
    }
    
    try:
        reponse = requests.get(url, params=params, timeout=30)
        reponse.raise_for_status()
        donnees = reponse.json()
        
        daily = donnees.get("daily", {})
        dates = daily.get("time", [])
        temp_min = daily.get("temperature_2m_min", [])
        temp_max = daily.get("temperature_2m_max", [])
        precip = daily.get("precipitation_sum", [])
        
        meteo_liste = []
        for i in range(len(dates)):
            meteo = MeteoJour(dates[i], temp_min[i], temp_max[i], precip[i])
            meteo_liste.append(meteo)
        
        print(f"Meteo collectee: {len(meteo_liste)} jours")
        return meteo_liste
    
    except requests.RequestException as e:
        print(f"Erreur collecte meteo: {e}")
        return []


def collecter_soleil(ville, date_debut, nb_jours=7):
    """Collecte les heures de lever / coucher de soleil via l'API sunrise-sunset.org (gratuite, sans cle)."""
    if not ville.est_initialisee():
        print("Ville non initialisee")
        return []
    
    lat = ville.get_latitude()
    lon = ville.get_longitude()
    
    try:
        debut = datetime.strptime(date_debut, "%Y-%m-%d")
    except ValueError:
        print("Format de date_debut invalide pour collecter_soleil (attendu AAAA-MM-JJ)")
        return []
    
    soleil_liste = []
    for i in range(nb_jours):
        date_jour = (debut + timedelta(days=i)).strftime("%Y-%m-%d")
        url = "https://api.sunrise-sunset.org/json"
        params = {
            "lat": lat,
            "lng": lon,
            "date": date_jour,
            "formatted": 0  # ISO 8601 en UTC
        }
        try:
            reponse = requests.get(url, params=params, timeout=15)
            reponse.raise_for_status()
            donnees = reponse.json()
            status = donnees.get("status")
            results = donnees.get("results", {})
            if status == "OK" and results:
                lever = results.get("sunrise")
                coucher = results.get("sunset")
                duree_sec = results.get("day_length")
                try:
                    duree_sec = int(duree_sec) if duree_sec is not None else None
                except (TypeError, ValueError):
                    duree_sec = None
                soleil = SoleilJour(date_jour, lever, coucher, duree_sec)
                soleil_liste.append(soleil)
        except requests.RequestException as e:
            print(f"Erreur collecte levers/couchers de soleil: {e}")
    
    if soleil_liste:
        print(f"Soleil (levers/couchers) collectes: {len(soleil_liste)} jours")
    return soleil_liste


# --- Export CSV ---

def exporter_hotels_csv(hotels, fichier):
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["OSM_ID", "Nom", "Latitude", "Longitude", "Etoiles", "Prix_Estime"])
        for hotel in hotels:
            writer.writerow([
                hotel._osm_id,
                hotel.nom,
                hotel.latitude,
                hotel.longitude,
                hotel.stars if hotel.stars else "",
                hotel.prix_estime
            ])
    print(f"Hotels exportes dans {fichier}")


def exporter_restaurants_csv(restaurants, fichier):
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["OSM_ID", "Nom", "Type", "Latitude", "Longitude", "Cuisine", "Prix_Estime"])
        for resto in restaurants:
            writer.writerow([
                resto._osm_id,
                resto.nom,
                resto.type_lieu,
                resto.latitude,
                resto.longitude,
                resto._cuisine if resto._cuisine else "",
                resto.prix_estime
            ])
    print(f"Restaurants exportes dans {fichier}")


def exporter_attractions_csv(attractions, fichier):
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["OSM_ID", "Nom", "Type", "Latitude", "Longitude", "Payant", "Prix_Estime"])
        for attr in attractions:
            writer.writerow([
                attr._osm_id,
                attr.nom,
                attr.type_lieu,
                attr.latitude,
                attr.longitude,
                "Oui" if attr.est_payant() else "Non",
                attr.prix_estime
            ])
    print(f"Attractions exportees dans {fichier}")


def exporter_meteo_csv(meteo_liste, fichier):
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Date", "Temp_Min", "Temp_Max", "Precipitation"])
        for meteo in meteo_liste:
            writer.writerow([
                meteo.date,
                meteo.temp_min,
                meteo.temp_max,
                meteo.precipitation
            ])
    print(f"Meteo exportee dans {fichier}")


# --- Fonctions utilitaires internes ---

def slugifier_nom_ville(nom_ville):
    """Transforme un nom de ville en identifiant simple pour les fichiers (multi-villes)."""
    # Normalisation: minuscules, suppression accents, espaces -> underscore
    texte = nom_ville.strip().lower()
    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    autorises = "abcdefghijklmnopqrstuvwxyz0123456789_-"
    resultat = []
    for c in texte:
        if c == " ":
            resultat.append("_")
        elif c in autorises:
            resultat.append(c)
    slug = "".join(resultat).strip("_")
    return slug or "ville"


# --- Fonctions API ---

def calculer_distance_duree(ville_depart, ville_arrivee, mode="driving-car", api_key=None):
    """Calcule distance et duree entre deux villes"""
    if not ville_depart.est_initialisee() or not ville_arrivee.est_initialisee():
        print("Villes non initialisees")
        return None, None
    
    if api_key is None:
        import math
        lat1, lon1 = ville_depart.latitude, ville_depart.longitude
        lat2, lon2 = ville_arrivee.latitude, ville_arrivee.longitude
        
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        dist = R * c
        duree_h = dist / 80
        
        return round(dist, 2), round(duree_h * 60, 0)
    
    try:
        url = f"https://api.openrouteservice.org/v2/directions/{mode}"
        headers = {
            'Authorization': api_key,
            'Content-Type': 'application/json'
        }
        
        coords = [
            [ville_depart.longitude, ville_depart.latitude],
            [ville_arrivee.longitude, ville_arrivee.latitude]
        ]
        
        response = requests.post(url, json={"coordinates": coords}, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        distance_km = data['routes'][0]['summary']['distance'] / 1000
        duree_min = data['routes'][0]['summary']['duration'] / 60
        
        print(f"Distance calculee: {distance_km:.2f} km, Duree: {duree_min:.0f} min")
        return round(distance_km, 2), round(duree_min, 0)
    
    except requests.RequestException as e:
        print(f"Erreur API: {e}")
        import math
        lat1, lon1 = ville_depart.latitude, ville_depart.longitude
        lat2, lon2 = ville_arrivee.latitude, ville_arrivee.longitude
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        dist = R * c
        return round(dist, 2), round(dist / 80 * 60, 0)


def estimer_prix_transport(distance_km, mode_transport):
    """Estime prix transport selon distance et mode"""
    tarifs = {
        "train": 0.15,
        "avion": 0.10,
        "bus": 0.08,
        "voiture": 0.12
    }
    
    prix_km = tarifs.get(mode_transport.lower(), 0.15)
    prix = distance_km * prix_km
    
    # Frais fixes pour avion
    if mode_transport.lower() == "avion":
        prix += 50
    
    return round(prix, 2)


def obtenir_taux_change(devise_base="EUR", devise_cible="USD"):
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{devise_base}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if devise_cible in data['rates']:
            taux = data['rates'][devise_cible]
            print(f"Taux de change {devise_base}/{devise_cible}: {taux:.4f}")
            return taux
        else:
            print(f"Devise {devise_cible} non trouvee")
            return None
    
    except requests.RequestException as e:
        print(f"Erreur recuperation taux de change: {e}")
        return None


def convertir_budget(montant, devise_base="EUR", devise_cible="USD"):
    taux = obtenir_taux_change(devise_base, devise_cible)
    if taux:
        montant_converti = montant * taux
        return round(montant_converti, 2)
    return None


def obtenir_infos_pays(nom_pays):
    try:
        url = f"https://restcountries.com/v3.1/name/{nom_pays}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data:
            pays = data[0]
            
            # Extraction des infos
            nom_officiel = pays.get('name', {}).get('official', nom_pays)
            capitale = pays.get('capital', ['N/A'])[0] if pays.get('capital') else 'N/A'
            
            # Monnaie
            currencies = pays.get('currencies', {})
            monnaie_code = list(currencies.keys())[0] if currencies else 'EUR'
            monnaie_nom = currencies.get(monnaie_code, {}).get('name', 'Euro') if currencies else 'Euro'
            monnaie_symbole = currencies.get(monnaie_code, {}).get('symbol', '€') if currencies else '€'
            
            # Langue
            languages = pays.get('languages', {})
            langue = list(languages.values())[0] if languages else 'Francais'
            
            # Fuseau horaire
            fuseau = pays.get('timezones', ['UTC'])[0]
            
            # Population
            population = pays.get('population', 0)
            
            # Region
            region = pays.get('region', 'Europe')
            
            infos = {
                'nom_officiel': nom_officiel,
                'capitale': capitale,
                'monnaie_code': monnaie_code,
                'monnaie_nom': monnaie_nom,
                'monnaie_symbole': monnaie_symbole,
                'langue': langue,
                'fuseau_horaire': fuseau,
                'population': population,
                'region': region
            }
            
            print(f"Infos pays recuperees: {nom_officiel}")
            return infos
        
        return None
    
    except requests.RequestException as e:
        print(f"Erreur recuperation infos pays: {e}")
        return None


def creer_carte_interactive(ville, hotels=None, restaurants=None, attractions=None, fichier="carte.html"):
    """Cree une carte interactive avec POIs"""
    if not ville.est_initialisee():
        print("Ville non initialisee")
        return None
    
    carte = folium.Map(
        location=[ville.latitude, ville.longitude],
        zoom_start=13,
        tiles='OpenStreetMap'
    )
    
    # Marqueur pour le centre ville
    folium.Marker(
        [ville.latitude, ville.longitude],
        popup=f"<b>{ville.nom_ville}</b><br>Centre ville",
        tooltip=ville.nom_ville,
        icon=folium.Icon(color='red', icon='info-sign')
    ).add_to(carte)
    
    # Ajouter les hotels
    if hotels:
        for hotel in hotels[:10]:  # Limiter a 10 pour la lisibilite
            folium.Marker(
                [hotel.latitude, hotel.longitude],
                popup=f"<b>{hotel.nom}</b><br>Hotel {hotel.stars}*<br>{hotel.prix_estime}€/nuit",
                tooltip=hotel.nom,
                icon=folium.Icon(color='blue', icon='home')
            ).add_to(carte)
    
    # Ajouter les restaurants
    if restaurants:
        for resto in restaurants[:15]:
            folium.Marker(
                [resto.latitude, resto.longitude],
                popup=f"<b>{resto.nom}</b><br>{resto.type_lieu}<br>{resto.prix_estime}€",
                tooltip=resto.nom,
                icon=folium.Icon(color='green', icon='cutlery')
            ).add_to(carte)
    
    # Ajouter les attractions
    if attractions:
        for attr in attractions[:15]:
            payant = "Payant" if attr.est_payant() else "Gratuit"
            folium.Marker(
                [attr.latitude, attr.longitude],
                popup=f"<b>{attr.nom}</b><br>{attr.type_lieu}<br>{payant}",
                tooltip=attr.nom,
                icon=folium.Icon(color='purple', icon='star')
            ).add_to(carte)
    
    # Sauvegarder
    carte.save(fichier)
    print(f"Carte interactive creee: {fichier}")
    return carte


def comparer_destinations(voyages_liste):
    """Compare plusieurs destinations"""
    if not voyages_liste or len(voyages_liste) < 2:
        print("Au moins 2 voyages necessaires pour comparaison")
        return None
    
    comparaison = []
    
    for voyage in voyages_liste:
        if voyage.budget:
            info = {
                'ville': voyage.ville.nom_ville,
                'nb_jours': voyage._nb_jours,
                'nb_personnes': voyage.nb_personnes,
                'budget_transport': voyage.budget.transport_cout,
                'budget_hebergement': voyage.budget.hebergement,
                'budget_restauration': voyage.budget.restauration,
                'budget_activites': voyage.budget.activites,
                'budget_total': voyage.budget.total,
                'nb_hotels': len(voyage.hotels),
                'nb_restaurants': len(voyage.restaurants),
                'nb_attractions': len(voyage.attractions)
            }
            comparaison.append(info)
    
    return comparaison


# --- Fonctions avancees multi-villes et interface texte ---

def analyser_meteo(meteo_liste):
    """Retourne un petit diagnostic sur la periode (favorable ou non)."""
    if not meteo_liste:
        return "Aucune donnee meteo disponible."

    nb_jours = len(meteo_liste)
    jours_pluvieux = sum(1 for m in meteo_liste if m.precipitation and m.precipitation > 3)
    temp_moyenne = sum((m.temp_min + m.temp_max) / 2 for m in meteo_liste) / nb_jours

    if jours_pluvieux == 0:
        commentaire_pluie = "Très peu de pluie prévue, période plutôt agréable."
    elif jours_pluvieux <= nb_jours / 3:
        commentaire_pluie = "Quelques jours de pluie, prévoir un parapluie."
    else:
        commentaire_pluie = "Beaucoup de pluie prévue, privilégier les activités en intérieur."

    commentaire_temp = f"Température moyenne prévue autour de {temp_moyenne:.1f}°C."
    return f"{commentaire_pluie} {commentaire_temp}"


def creer_voyage_pour_ville(nom_ville, utilisateur, date_debut, nb_jours, nb_personnes=2,
                            api_key=None, dossier_data=\"data\", nom_pays=None):
    \"\"\"Cree un objet Voyage complet pour une ville donnee (multi-villes).\"\"\"
    ville = Ville(nom_ville)
    if not ville.recuperer_coordonnees():
        print(f\"Impossible de recuperer les coordonnees pour {nom_ville}.\")
        return None
    ville.recuperer_description()

    voyage = Voyage(utilisateur, ville, date_debut, nb_jours, nb_personnes)
    voyage.creer_programme()

    # Collecte des POI et meteo
    hotels = collecter_hotels(ville)
    for h in hotels:
        h.estimer_prix()
        voyage.ajouter_hotel(h)

    restaurants = collecter_restaurants(ville)
    for r in restaurants:
        r.estimer_prix()
        voyage.ajouter_restaurant(r)

    attractions = collecter_attractions(ville)
    for a in attractions:
        a.estimer_prix()
        voyage.ajouter_attraction(a)

    meteo_liste = collecter_meteo(ville, nb_jours=nb_jours)
    for m in meteo_liste:
        voyage.ajouter_meteo(m)

    # Levers / couchers de soleil (API sunrise-sunset.org)
    soleil_liste = collecter_soleil(ville, date_debut, nb_jours=nb_jours)
    for s in soleil_liste:
        voyage.ajouter_soleil(s)

    # Programme automatique
    voyage.generer_programme_automatique()

    # Calcul du budget
    voyage.calculer_budget()

    # Creation du dossier data
    os.makedirs(dossier_data, exist_ok=True)
    slug = slugifier_nom_ville(ville.nom_ville)

    # Exports specifiques a la ville
    if hotels:
        exporter_hotels_csv(hotels, os.path.join(dossier_data, f\"{slug}_hotels.csv\"))
    if restaurants:
        exporter_restaurants_csv(restaurants, os.path.join(dossier_data, f\"{slug}_restaurants.csv\"))
    if attractions:
        exporter_attractions_csv(attractions, os.path.join(dossier_data, f\"{slug}_attractions.csv\"))
    if meteo_liste:
        exporter_meteo_csv(meteo_liste, os.path.join(dossier_data, f\"{slug}_meteo.csv\"))
    if voyage.budget:
        voyage.budget.exporter_csv(os.path.join(dossier_data, f\"{slug}_budget.csv\"))

    # Carte interactive
    try:
        creer_carte_interactive(ville, hotels, restaurants, attractions,
                                fichier=os.path.join(dossier_data, f\"{slug}_carte.html\"))
    except Exception as e:
        # On ne bloque pas le reste du programme si Folium pose probleme
        print(f\"Erreur lors de la creation de la carte: {e}\")

    # Infos pays (optionnel)
    if nom_pays:
        infos_pays = obtenir_infos_pays(nom_pays)
        if infos_pays and voyage.budget:
            code_monnaie = infos_pays.get(\"monnaie_code\", \"EUR\")
            if code_monnaie != \"EUR\":
                montant_converti = convertir_budget(voyage.budget.total, \"EUR\", code_monnaie)
                if montant_converti is not None:
                    print(f\"Budget total estime dans la devise locale ({code_monnaie}): {montant_converti} {code_monnaie}\")

    return voyage


def afficher_resume_voyage(voyage):
    \"\"\"Affiche un resume lisible d'un voyage dans la console.\"\"\"
    if voyage is None:
        print(\"Aucun voyage a afficher.\")
        return

    print(\"\\n\" + \"=\" * 60)
    print(str(voyage))
    print(\"=\" * 60)
    if voyage.ville.description:
        print(f\"Ville: {voyage.ville.nom_ville} - {voyage.ville.description}\")
    print(f\"Nombre de jours: {voyage._nb_jours}, Nombre de personnes: {voyage.nb_personnes}\")
    print(f\"Nombre d'hotels trouves: {len(voyage.hotels)}\")
    print(f\"Nombre de restaurants trouves: {len(voyage.restaurants)}\")
    print(f\"Nombre d'attractions trouvees: {len(voyage.attractions)}\")

    if voyage.budget:
        voyage.budget.afficher()

    if voyage.meteo:
        diagnostic = analyser_meteo(voyage.meteo)
        print(\"\\nMeteo (resume):\", diagnostic)

    if voyage.soleil:
        durees = [s.duree_heures for s in voyage.soleil if s.duree_heures is not None]
        if durees:
            duree_moy = sum(durees) / len(durees)
            print(f"\nDuree moyenne du jour (lumiere): {duree_moy:.2f} h")


def exporter_resume_html(voyage, dossier_data="data"):
    """Exporte un resume du voyage dans un fichier HTML, avec lien vers la carte."""
    if voyage is None:
        return None

    os.makedirs(dossier_data, exist_ok=True)
    slug = slugifier_nom_ville(voyage.ville.nom_ville)
    chemin = os.path.join(dossier_data, f"{slug}_resume.html")

    titre = f"Voyage a {voyage.ville.nom_ville}"
    description = voyage.ville.description or ""

    budget = voyage.budget
    html_budget = ""
    if budget:
        html_budget = f"""
        <h2>Budget estime</h2>
        <ul>
          <li>Transport : {budget.transport_cout:.2f} &euro;</li>
          <li>Hebergement : {budget.hebergement:.2f} &euro;</li>
          <li>Restauration : {budget.restauration:.2f} &euro;</li>
          <li>Activites : {budget.activites:.2f} &euro;</li>
          <li><strong>Total : {budget.total:.2f} &euro;</strong></li>
        </ul>
        """

    diagnostic_meteo = ""
    if voyage.meteo:
        diagnostic_meteo = analyser_meteo(voyage.meteo)

    duree_jour = ""
    if voyage.soleil:
        durees = [s.duree_heures for s in voyage.soleil if s.duree_heures is not None]
        if durees:
            duree_moy = sum(durees) / len(durees)
            duree_jour = f"Duree moyenne du jour : {duree_moy:.2f} h de lumiere."

    nb_hotels = len(voyage.hotels)
    nb_restos = len(voyage.restaurants)
    nb_attr = len(voyage.attractions)

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>{titre}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 2rem; background-color: #f7f7f7; }}
    h1, h2 {{ color: #2c3e50; }}
    .card {{ background: #fff; padding: 1.5rem; margin-bottom: 1rem; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
    a.button {{ display: inline-block; padding: 0.6rem 1rem; background: #3498db; color: #fff; text-decoration: none; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>{titre}</h1>
  <div class="card">
    <h2>Informations generales</h2>
    <p><strong>Voyageur :</strong> {voyage.utilisateur.get_nom_complet()}</p>
    <p><strong>Ville :</strong> {voyage.ville.nom_ville}</p>
    <p><strong>Duree :</strong> {voyage._nb_jours} jour(s) pour {voyage.nb_personnes} personne(s)</p>
    <p>{description}</p>
  </div>

  <div class="card">
    <h2>Points d'interet trouves</h2>
    <p>Hotels : {nb_hotels} &mdash; Restaurants : {nb_restos} &mdash; Attractions : {nb_attr}</p>
  </div>

  <div class="card">
    {html_budget}
  </div>

  <div class="card">
    <h2>Meteo et lumiere</h2>
    <p>{diagnostic_meteo}</p>
    <p>{duree_jour}</p>
  </div>

  <div class="card">
    <h2>Carte interactive</h2>
    <p>
      <a class="button" href="{slug}_carte.html">Ouvrir la carte interactive</a>
    </p>
  </div>
</body>
</html>
"""

    with open(chemin, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Resume HTML du voyage genere : {chemin}")
    return chemin


def saisir_entier(message, valeur_par_defaut=None):
    """Saisie robuste d'un entier."""
    while True:
        texte = input(message).strip()
        if not texte and valeur_par_defaut is not None:
            return valeur_par_defaut
        try:
            return int(texte)
        except ValueError:
            print(\"Veuillez saisir un nombre entier valide.\")


def creer_voyage_interactif():
    \"\"\"Flux interactif pour creer un voyage simple sur une ville.\"\"\"
    print(\"\\nCreation d'un nouveau voyage\")    
    prenom = input(\"Prenom de l'utilisateur: \").strip() or \"Voyageur\"
    nom = input(\"Nom de l'utilisateur: \").strip() or \"Inconnu\"
    budget_str = input(\"Budget de reference (en EUR, facultatif): \").strip()
    try:
        budget_val = float(budget_str) if budget_str else 1000.0
    except ValueError:
        budget_val = 1000.0

    utilisateur = Utilisateur(nom, prenom, budget=budget_val)

    nom_ville = input(\"Ville de destination (ex: Paris, Lyon, Barcelone): \").strip() or \"Paris\"
    nom_pays = input(\"Pays de la ville (ex: France, Espagne) [facultatif]: \").strip() or None
    date_debut = input(\"Date de debut (format AAAA-MM-JJ, ex: 2026-04-15): \").strip() or datetime.today().strftime(\"%Y-%m-%d\")
    nb_jours = saisir_entier(\"Nombre de jours de voyage [3]: \", valeur_par_defaut=3)
    nb_personnes = saisir_entier(\"Nombre de personnes [2]: \", valeur_par_defaut=2)

    voyage = creer_voyage_pour_ville(
        nom_ville,
        utilisateur,
        date_debut,
        nb_jours,
        nb_personnes=nb_personnes,
        api_key=None,
        dossier_data=\"data\",
        nom_pays=nom_pays,
    )

    afficher_resume_voyage(voyage)
    exporter_resume_html(voyage, dossier_data="data")
    return voyage


def comparer_voyages_interactif():
    \"\"\"Permet de comparer plusieurs destinations via l'interface texte.\"\"\"
    print(\"\\nComparaison de plusieurs destinations\")
    nb = saisir_entier(\"Combien de villes souhaitez-vous comparer ? (2-4) [2]: \", valeur_par_defaut=2)
    if nb < 2:
        nb = 2
    if nb > 4:
        nb = 4

    voyages = []
    comparateur = ComparateurDestinations()

    prenom = input(\"Prenom de l'utilisateur: \").strip() or \"Voyageur\"
    nom = input(\"Nom de l'utilisateur: \").strip() or \"Inconnu\"
    budget_str = input(\"Budget de reference (en EUR, facultatif): \").strip()
    try:
        budget_val = float(budget_str) if budget_str else 1000.0
    except ValueError:
        budget_val = 1000.0
    utilisateur = Utilisateur(nom, prenom, budget=budget_val)

    date_debut = input(\"Date de debut (format AAAA-MM-JJ, ex: 2026-04-15): \").strip() or datetime.today().strftime(\"%Y-%m-%d\")
    nb_jours = saisir_entier(\"Nombre de jours de voyage [3]: \", valeur_par_defaut=3)
    nb_personnes = saisir_entier(\"Nombre de personnes [2]: \", valeur_par_defaut=2)

    for i in range(nb):
        print(f\"\\nVille {i+1}:\")
        nom_ville = input(\"  Nom de la ville: \").strip() or f\"Ville{i+1}\"
        nom_pays = input(\"  Pays de la ville [facultatif]: \").strip() or None
        voyage = creer_voyage_pour_ville(
            nom_ville,
            utilisateur,
            date_debut,
            nb_jours,
            nb_personnes=nb_personnes,
            api_key=None,
            dossier_data=\"data\",
            nom_pays=nom_pays,
        )
        if voyage:
            voyages.append(voyage)
            comparateur.ajouter_voyage(voyage)

    if len(voyages) < 2:
        print(\"Pas assez de voyages valides pour comparer.\")
        return

    print(\"\\nResultats de la comparaison:\")
    comparaison = comparateur.comparer()
    if not comparaison:
        print(\"Impossible de comparer les voyages.\")
        return

    for info in comparaison:
        print(\"-\" * 60)
        print(f\"Ville: {info['ville']} - Budget total: {info['budget_total']:.2f} €\")
        print(f\"  Jours: {info['nb_jours']}, Personnes: {info['nb_personnes']}\")
        print(f\"  Transport: {info['budget_transport']:.2f} €, Hebergement: {info['budget_hebergement']:.2f} €\")
        print(f\"  Restauration: {info['budget_restauration']:.2f} €, Activites: {info['budget_activites']:.2f} €\")
        print(f\"  POI: Hotels={info['nb_hotels']}, Restaurants={info['nb_restaurants']}, Attractions={info['nb_attractions']}\")
        print(f\"  Cout par jour: {info['cout_par_jour']:.2f} €, Cout par personne: {info['cout_par_personne']:.2f} €\")

    meilleur = comparateur.meilleur_rapport_qualite_prix()
    moins_cher = comparateur.destination_moins_chere()

    print(\"\\n\" + \"=\" * 60)
    if meilleur:
        print(f\"Meilleur rapport qualite/prix: {meilleur['ville']} (score {meilleur['score']:.4f})\")
    if moins_cher:
        print(f\"Destination la moins chere: {moins_cher['ville']} ({moins_cher['budget_total']:.2f} €)\")
    print(\"=\" * 60)


def afficher_menu_principal():
    print(\"\\n\" + \"=\" * 60)
    print(\"APPLICATION MONVOYAGE - MENU PRINCIPAL\")
    print(\"=\" * 60)
    print(\"1. Creer un voyage simple\")
    print(\"2. Comparer plusieurs destinations\")
    print(\"3. Quitter\")


if __name__ == \"__main__\":
    while True:
        afficher_menu_principal()
        choix = input(\"Votre choix (1-3): \").strip()
        if choix == \"1\":
            creer_voyage_interactif()
        elif choix == \"2\":
            comparer_voyages_interactif()
        elif choix == \"3\":
            print(\"Au revoir !\")
            break
        else:
            print(\"Choix invalide, veuillez recommencer.\")

