# Bankroll — Édition Plato & Modes Innovants (3 à 6 joueurs)

Application web multijoueur inspirée de **Bankroll (Plato)**, conçue pour fonctionner de manière fluide et fiable sur **PythonAnywhere** (WSGI standard, sans WebSockets ni threads en arrière-plan, stockage SQLite WAL ou MySQL).

---

## Fonctionnalités

### Règles fidèles à Bankroll (Plato)
- **Plateau 8×8 authentique (28 cases, sens horaire)** : 20 villes en 7 groupes de couleur (Bangkok, Le Caire, Madrid, Rio, Mexico, Delhi, Istanbul, Athènes, Rome, Berlin, Moscou, Séoul, Sydney, Dubaï, Singapour, Paris, Londres, Zurich, Tokyo, New York), 4 propriétés publiques (Gare, Aéroport, Port, Centrale) et les 4 coins (Départ, Prison, Enchères, et l'unique case Chance).
- **1 dé (6 = rejouer)** avec règle optionnelle des 3 six consécutifs → Prison.
- **Capital de départ échelonné** selon l'ordre aléatoire (+`$100` par rang).
- **Monopole & Bâtiments** : jusqu'à **3 bâtiments** par ville une fois le bloc couleur complet.
- **Propriétés Publiques** : loyer de base `$50` multiplié par le nombre de propriétés publiques détenues.
- **Revente à la banque à 80%** de la valeur investie.
- **Dette & Faillite** : découvert autorisé jusqu'à `-$500` (configurable), recouvrement par vente de biens avant faillite.
- **Prison** : 3 tours ou caution `$150`, avec possibilité de continuer à percevoir ses loyers (option Plato).
- **Case Enchères (Échange)** : mise aux enchères d'une propriété pour échange contre une propriété adverse avec prime de **`+$100` chacun**.

### 6 Modes de jeu innovants
1. **Classique Plato** — Les règles authentiques de Bankroll.
2. **Bourse Dynamique** — Un événement boursier change les loyers et coûts de construction à chaque tour (Boom +50%, Krach -30%, Transports +60%, Subvention).
3. **OPA Hostile** — Rachetez de force les villes adverses en atterrissant dessus (150% / 200% de la valeur), sauf si protégées par un Bouclier Anti-OPA.
4. **Chaos & Pouvoirs** — Cartes Pouvoir tactiques (*Dé Pipé*, *Bouclier Loyer*, *Sabotage*, *Vol Express*, *Audit Fiscal*, *Boom Privé*).
5. **Enchères Totales** — Zéro prix fixe : chaque propriété libre déclenche immédiatement une enchère cash multijoueur.
6. **Turbo Blitz** — Parties rapides avec 2 terrains de départ, salaire `$400` et inflation des loyers (`+25%` tous les 3 tours).

### Personnalisation complète par l'hôte (3 à 6 joueurs)
- Choix du nombre max de joueurs (3 à 6), ajout de **Bots IA** pour compléter une table.
- Objectif de valeur nette (`$3,000`, `$5,000`, `$7,000`, `$10,000` ou Dernier survivant), limite de tours, système 1 ou 2 dés, Cagnotte Impôts, échanges libres, chrono par tour, etc.

---

## Installation & Lancement en local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Ouvrez `http://127.0.0.1:5050` dans votre navigateur.

Lancer les tests :

```bash
python -m unittest discover -s tests -v
```

---

## Déploiement Gratuit en Ligne

### Option 1 : Render.com (Gratuit, 1-clic — Recommandé)
Le projet inclut `render.yaml` et `Procfile` pour publier votre jeu gratuitement sur **https://render.com** sans configuration manuelle :

1. Poussez ce dossier sur un dépôt **GitHub**.
2. Connectez-vous sur **https://render.com** → **New +** → **Blueprint** (ou **Web Service**).
3. Sélectionnez votre dépôt GitHub : Render détecte automatiquement `render.yaml` (`pip install -r requirements.txt` et `gunicorn wsgi:application`), installe le serveur sur le plan **Free** et vous donne une URL publique `https://votre-app.onrender.com` partageable avec 3 à 6 amis !

*(Sur Render, la base SQLite est automatiquement placée dans `/tmp/bankroll.db` pour des lectures/écritures rapides sans verrouillage réseau.)*

---

### Option 2 : PythonAnywhere (Gratuit)

1. **Importer le projet** dans votre répertoire personnel (ex. `/home/<utilisateur>/plato`).
2. **Créer un environnement virtuel** dans un terminal Bash PythonAnywhere :
   ```bash
   cd ~/plato
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Configurer l'onglet Web sur PythonAnywhere** :
   - Créez une nouvelle Web App (*Manual configuration* → Python 3.10/3.11/3.12).
   - Renseignez le chemin du Virtualenv : `/home/<utilisateur>/plato/.venv`.
   - Renseignez *Static files* (optionnel mais recommandé) : URL `/static/` → Directory `/home/<utilisateur>/plato/static`.
   - Éditez le **WSGI configuration file** et remplacez son contenu par :
     ```python
     import os
     import sys

     path = "/home/<utilisateur>/plato"
     if path not in sys.path:
         sys.path.insert(0, path)

     from wsgi import application
     ```
4. **Base de données (SQLite par défaut ou MySQL recommandé)** :
   - Par défaut, SQLite en mode WAL (`data/bankroll.db`) fonctionne immédiatement pour jouer entre amis (3–6 joueurs).
   - Pour une charge plus élevée sur PythonAnywhere, activez une base **MySQL** dans l'onglet *Databases* et définissez dans le fichier WSGI (avant `from wsgi import application`) :
     ```python
     os.environ["MYSQL_HOST"] = "<utilisateur>.mysql.pythonanywhere-services.com"
     os.environ["MYSQL_USER"] = "<utilisateur>"
     os.environ["MYSQL_PASSWORD"] = "<mot_de_passe>"
     os.environ["MYSQL_DATABASE"] = "<utilisateur>$bankroll"
     ```
5. Cliquez sur **Reload** dans l'onglet *Web* et partagez le lien de votre salle !
