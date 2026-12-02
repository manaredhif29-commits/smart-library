# Smart Library Management System

Application desktop de gestion de bibliothèque, développée en **Python 3** avec Tkinter (ttk), SQLite, Pandas, Matplotlib et ReportLab. Elle correspond au mini-projet 4.

## Installation et lancement

```bash
pip install -r requirements.txt
python main.py
```

> Tkinter est inclus avec Python sous Windows et macOS. Sous Linux : `sudo apt install python3-tk`.

Au premier lancement, la base `library.db` est créée puis remplie avec des **données de démonstration** : 47 livres, 25 adhérents, et environ 12 mois d'emprunts, de retours et de réservations, simulés à partir des vraies règles métier.

| Compte | Mot de passe | Rôle |
|---|---|---|
| `admin` | `admin123` | Administrateur |
| `biblio` | `biblio123` | Bibliothécaire |
| `membre` | `membre123` | Adhérent (Amina Benali) |

Options : `python main.py --reset` (recrée la base de démonstration), `--empty` (base vide avec seulement le compte admin), `--db fichier.db`.

Tests unitaires : `python -m unittest discover tests` (23 tests).

## Fonctionnalités

**Acteurs et droits**
- **Administrateur** : accès complet, y compris la gestion des livres, des adhérents, des utilisateurs et des paramètres.
- **Bibliothécaire** : emprunts, retours, réservations, consultation du catalogue et des adhérents, historique et relevés.
- **Adhérent** : catalogue et recherche, ses emprunts, ses réservations (il peut réserver ou annuler) et ses recommandations.

**A. Livres** : ajout, modification et suppression, avec validation de l'ISBN-10/13 (clé de contrôle). Recherche par titre, auteur, ISBN ou catégorie. Filtres par catégorie et disponibilité, tri sur plusieurs critères (et par clic sur l'en-tête des colonnes). Gestion des exemplaires.

**B. Adhérents** : ajout, modification, suppression ou désactivation. Recherche par nom ou identifiant (`ADH-0001`). La fiche détaillée regroupe l'historique des emprunts, les réservations et les recommandations.

**C. Emprunts et retours** : vérification automatique de la disponibilité, du quota, des retards et des exemplaires réservés. La date limite est calculée automatiquement. Au retour, le stock est mis à jour et la pénalité est calculée (tarif journalier, jours de tolérance, plafond). Le règlement des pénalités est suivi.

**D. Réservations** : uniquement pour un livre indisponible. Les demandes sont traitées dans une file d'attente ordonnée. Au retour du livre, la réservation passe automatiquement à « Disponible » et l'exemplaire est mis de côté N jours. Après ce délai, la réservation expire et passe au suivant. Annulation et transformation en emprunt sont possibles.

**E. Historique** : toutes les opérations sont tracées. Filtres par période, adhérent, livre, type ou texte. Export **CSV** (compatible Excel) et **PDF**. **Relevé PDF** des emprunts d'un adhérent.

**F. Tableau de bord** : 8 indicateurs (livres, adhérents, disponibles, empruntés, emprunts en cours, retards, réservations, pénalités). Graphiques : emprunts par mois, emprunts par catégorie, livres les plus empruntés, disponibilité par catégorie.

### Fonctionnalités avancées (les 4 sont implémentées)
1. **Système de recommandation** (`library/advanced.py`) : score hybride qui combine l'affinité de catégorie (pondérée par la récence), l'affinité d'auteur, le filtrage collaboratif (« les lecteurs qui ont emprunté X ont aussi emprunté Y ») et la popularité. Chaque suggestion est justifiée.
2. **Recherche intelligente** : recherche approximative, sans tenir compte des accents ni de la casse, et tolérante aux fautes (`difflib`). Par exemple, « agata cristi » trouve Agatha Christie. La fonction « Vouliez-vous dire… ? » propose une correction quand il n'y a aucun résultat.
3. **Alertes automatiques** : retards, échéances proches, réservations disponibles ou sur le point d'expirer, et pénalités dues. Les alertes s'affichent à la connexion, dans le tableau de bord et dans l'espace adhérent.
4. **Analyse prédictive** : prévision du mois suivant par catégorie. Elle combine une régression linéaire (`numpy.polyfit`), une moyenne mobile pondérée et les réservations en attente. Un graphique montre la tendance avec la prévision.

## Architecture

```
smart_library/
├── main.py                 point d'entrée
├── library/                logique métier (sans interface, testable)
│   ├── database.py         schéma SQLite + accès aux données
│   ├── models.py           classes Book, Member, User, Loan, Reservation (POO)
│   ├── services.py         services : livres, adhérents, circulation, historique, auth, paramètres
│   ├── stats.py            statistiques (Pandas)
│   ├── advanced.py         recommandation, recherche intelligente, alertes, prédiction
│   ├── charts.py           graphiques Matplotlib
│   ├── reports.py          exports CSV et PDF (ReportLab)
│   ├── seed.py             données de démonstration
│   └── utils.py            dates, validation (ISBN, e-mail), normalisation du texte
├── gui/                    interface Tkinter / ttk
│   ├── app.py              connexion + fenêtre principale (navigation selon le rôle)
│   ├── theme.py, widgets.py
│   └── pages/              tableau de bord, livres, adhérents, emprunts, réservations,
│                           historique, utilisateurs, paramètres, espace adhérent
└── tests/test_library.py
```

L'interface ne communique jamais directement avec SQLite. Elle passe par la façade `Library`, qui regroupe les services. Les écritures liées entre elles (emprunt + stock + historique, par exemple) sont exécutées dans une **transaction**. Les mots de passe sont hachés avec **PBKDF2-SHA256** et un sel.

Les règles (durée d'emprunt, quota, pénalité par jour, plafond, tolérance, délai de mise de côté, devise…) se modifient dans **Paramètres** (compte administrateur).
