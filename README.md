# SmartWater IoT – Surveillance du niveau d'eau

Application Django qui reçoit les mesures d'un **ESP32 + capteur ultrason**, calcule le niveau
d'eau, déclenche des alertes et affiche un tableau de bord en temps réel. Elle suit le
cahier des charges `SmartWater_IoT_Projet.pdf`, avec en plus une table **roles**.

```
ESP32 + JSN-SR04T/HC-SR04 ──HTTP POST /api/mesures/──┐
                          └─MQTT smartwater/capteurs/<id>/mesure─► mqtt_listener ─┤
                                                                                  ▼
                               Django (calcul du niveau, alertes, API REST) ── MySQL
                                                                                  ▲
                         Navigateur (pages Django, rafraîchies toutes les 5 s via l'API)
```

> 📘 **Guide illustré (PDF)** : [docs/SmartWater_IoT_Guide_connexion_et_fonctionnement.pdf](docs/SmartWater_IoT_Guide_connexion_et_fonctionnement.pdf) – fonctionnement de l'application et connexion pas à pas.
>
> 🚀 **Mise en ligne sur un serveur avec Docker et un nom de domaine** : voir la section [en bas de ce fichier](#-mise-en-ligne-sur-un-serveur-vps-avec-docker-et-un-nom-de-domaine).

## Installation (Windows)

```bat
cd smartwater
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

1. Démarrez WAMP/XAMPP et créez une base vide **`smartwater`** (phpMyAdmin → Nouvelle base, interclassement `utf8mb4_unicode_ci`).
2. Créez les tables et les données de démonstration :

```bat
python manage.py migrate
python manage.py init_donnees
python manage.py runserver 0.0.0.0:8000
```

3. Ouvrez http://127.0.0.1:8000 et connectez-vous avec **admin@smartwater.local** / **SmartWater2026!**
   (changez ce mot de passe ensuite).

> Autre méthode : importer `db/smartwater.sql` dans phpMyAdmin. C'est le même schéma.
> `python manage.py migrate` ne fera alors plus rien.
>
> Essai sans MySQL : mettez `DB_ENGINE=sqlite` dans `.env`.

## Faire arriver des mesures

| Méthode | Commande |
|---|---|
| **Simulateur** (sans matériel) | `python manage.py simuler_capteur` (options : `--scenario vidange`, `--intervalle 5`) |
| Simulateur qui passe par l'API, comme un vrai ESP32 | `python manage.py simuler_capteur --http http://127.0.0.1:8000/api/mesures/` |
| **ESP32 en HTTP** | `firmware/esp32_smartwater/esp32_smartwater.ino` avec `MODE_HTTP` |
| **ESP32 en MQTT** | Broker Mosquitto + `python manage.py mqtt_listener`, firmware avec `MODE_MQTT` |

La clé d'API de chaque capteur se trouve dans **Réservoirs → Modifier**.

## 🌍 Smart Environment (plateforme environnementale)

La plateforme **Smart Environment** complète SmartWater avec **4 modules** (qualité de l'air,
météorologie, niveau d'eau, qualité de l'eau), **3 stations**, **34 capteurs**, **8 scénarios** et des
alertes. Chaque mesure indique sa provenance : **API**, **SIMULATED** ou **REAL**.

- **Smart Air et Smart Weather** consomment les API publiques **Open-Meteo** (source `API`) : particules
  PM2.5/PM10, CO₂, ozone, indice AQI, température et humidité extérieures, pression, précipitations, vent.
- **Smart Water Level et Smart Water Quality** restent simulés (`SIMULATED`) : niveau d'eau, pH,
  turbidité, température et conductivité de l'eau.
- Les capteurs physiques (ESP32) pourront remplacer les capteurs virtuels et publier des mesures `REAL`.
- **Les réservoirs SmartWater sont reliés au module Niveau d'eau** : chaque mesure reçue de l'ESP32
  (`/api/mesures/` ou MQTT) est recopiée en `REAL` (niveau %, distance cm, volume L) sur une station
  « Réservoir … ». `init_environnement` relie les capteurs existants ; pour un nouveau capteur :
  `python manage.py lier_reservoirs` (tous) ou `python manage.py lier_reservoirs 3` (capteur n° 3).
- Les données **Air et Météo** (Open-Meteo) sont **publiques** : la page `/env/public/` est accessible
  **sans authentification**. Le reste de la plateforme reste protégé.

```bat
python manage.py migrate
python manage.py init_environnement          # 4 modules, 34 capteurs, 8 scénarios, règles, historique simulé
python manage.py runserver 0.0.0.0:8000
```

Ouvrez **http://127.0.0.1:8000/env/public/** pour les données publiques (ou `/env/` avec un compte
administrateur). Deux processus tournent en continu, indépendamment du navigateur :

```bat
python manage.py openmeteo_sync              # mesures API Air/Weather (boucle ; Ctrl+C pour arrêter)
python manage.py openmeteo_sync --une-fois   # une seule synchronisation Open-Meteo (test)

python manage.py moteur_virtuel              # capteurs simulés (niveau et qualité de l'eau)
python manage.py moteur_virtuel --une-fois   # un seul cycle (test)
```

Le moteur virtuel ignore les capteurs `API` et `REAL` : il ne touche qu'aux capteurs simulés.
Exception : les scénarios **Pollution de l'air**, **Fortes pluies** et **Risque d'inondation** prennent
la main sur les capteurs Air/Météo concernés le temps de la session (mesures marquées `SIMULATED`) ;
`openmeteo_sync` les laisse alors de côté, puis reprend à l'arrêt du scénario.

`demarrer.bat` lance les 4 processus d'un coup : serveur (port 5000), simulateur SmartWater,
moteur virtuel et synchronisation Open-Meteo.

**Scénarios** : environnement normal, pollution de l'air, fortes pluies, risque d'inondation, pénurie
d'eau, contamination de l'eau, panne de capteur, scénario personnalisé.

**Alertes** : une seule alerte ouverte par règle et par capteur. Si la situation persiste, le compteur
d'occurrences augmente (« ×3 ») au lieu de créer une nouvelle alerte. Cycle : **Ouverte → Acquittée →
Résolue**, avec le nom de la personne qui acquitte ou résout. API : `POST /env/api/alertes/<id>/acquitter/`
et `/resoudre/`.

**Détection d'inondation** (croisement Météo × Niveau d'eau) : une alerte **critique** par station quand
la pluie dépasse **10 mm/h** et que le niveau monte de **5 points en 30 min** (ou dépasse 90 %).
Elle se résout seule quand la pluie retombe.

**Doublons** : chaque mesure porte un `message_id` unique. Un ESP32 peut l'envoyer
(`{"value": 7.1, "message_id": "uuid"}`) ; si le même message arrive deux fois, la seconde copie est
ignorée (réponse `200` avec `"doublon": true`).


| Page | URL |
|---|---|
| Données publiques (sans login) | `/env/public/` |
| Dashboard environnemental | `/env/` |
| Modules | `/env/modules/<code>/` (`air`, `meteo`, `eau_niveau`, `eau_qualite`) |
| Centre de contrôle (admin) | `/env/controle/` |
| Scénarios | `/env/scenarios/` |
| Capteurs | `/env/capteurs/` |
| Alertes | `/env/alertes/` |
| Cartographie | `/env/carte/` |
| Journaux (admin) | `/env/journaux/` |

API (`/env/api/`, session ou HTTP Basic) : `dashboard/`, `modules/`, `modules/<code>/`, `series/`,
`control/` (admin), `capteurs/`, `alertes/`, `scenarios/`, `stations/`, `carte/`, `journaux/`.
API publique (sans authentification) : `public/` (Air et Météo uniquement).
Ingestion matérielle : `POST /env/api/mesures/` avec l'en-tête `X-API-Key`.

MQTT : les capteurs publient sur `smartwater/capteurs/env/<id_ou_code>/mesure` (préfixe réglable
avec `MQTT_TOPIC_PREFIXE`). Écoute : `python manage.py mqtt_env_listener`.

## Base de données

| Table | Champs principaux |
|---|---|
| `roles` | id_role, nom (admin, utilisateur, technicien…), libelle, description, est_administrateur |
| `utilisateurs` | id_utilisateur, nom, email, mot_de_passe (**haché**), id_role, actif, notif_email/push/son |
| `reservoirs` | id_reservoir, id_utilisateur, nom, emplacement, capacite_litres, seuil_bas, seuil_haut |
| `capteurs` | id_capteur, id_reservoir, modele, hauteur_cm, statut, cle_api, frequence_envoi_s, derniere_communication |
| `mesures` | id_mesure, id_capteur, distance_cm, niveau_pct, date_mesure |
| `alertes` | id_alerte, id_reservoir, type (niveau_bas, niveau_haut, info), message, lue, date_alerte |

Niveau (%) = (hauteur_cm − distance_cm) / hauteur_cm × 100, borné entre 0 et 100.

Une alerte est créée au **franchissement** d'un seuil, pas à chaque mesure :
- `niveau_bas` s'affiche « Critique » ;
- `niveau_haut` s'affiche « Avertissement » ;
- `info` sert au retour à la normale et au capteur revenu en ligne.

Les alertes critiques sont aussi envoyées par e-mail. En développement, l'e-mail s'affiche dans la console.

## Rôles

- Un rôle **administrateur** voit et gère tous les réservoirs. Il a aussi accès à la page **Rôles & utilisateurs** et à `/admin/`.
- Les autres rôles ne voient que **leurs** réservoirs.
- Les rôles `admin` et `utilisateur` sont protégés (on ne peut pas les supprimer).
- Il reste toujours au moins un administrateur actif.

## API REST (`/api/`)

| Méthode | URL | Rôle |
|---|---|---|
| POST | `/api/mesures/` | **ESP32** : en-tête `X-API-Key`, corps `{"distance_cm": 45.5}` |
| GET | `/api/reservoirs/<id>/niveau/` | **niveau en temps réel**, volume, statut, état |
| GET | `/api/dashboard/?reservoir=<id>&periode=24h` | tout le tableau de bord |
| GET | `/api/reservoirs/<id>/serie/?periode=1h\|24h\|7j\|30j` | points du graphique |
| GET/POST/PUT/DELETE | `/api/reservoirs/` | gestion des réservoirs |
| GET | `/api/mesures-liste/?reservoir=<id>&limite=100` | dernières mesures |
| GET | `/api/alertes/?non_lues=1` et POST `/api/alertes/<id>/lue/` | alertes |
| GET | `/api/moi/` | utilisateur connecté |

Authentification : session du navigateur, ou HTTP Basic (e-mail et mot de passe). Exemple :

```bash
curl -u admin@smartwater.local:SmartWater2026! http://127.0.0.1:8000/api/reservoirs/1/niveau/
curl -X POST http://127.0.0.1:8000/api/mesures/ -H "X-API-Key: <cle>" -H "Content-Type: application/json" -d "{\"distance_cm\": 45.5}"
```

L'API est prête pour une interface React (prévue dans le PDF). Les pages Django actuelles l'utilisent déjà pour le temps réel.

## Gestion des utilisateurs

Un administrateur gère tout depuis **Utilisateurs & rôles** :
- il crée un compte (nom, e-mail, rôle, mot de passe) ;
- il le modifie : rôle, activation ou désactivation, nouveau mot de passe ;
- il le supprime. Ses réservoirs peuvent alors être transférés sur le compte de l'administrateur.

Protections : on ne peut pas supprimer son propre compte, et il reste toujours un administrateur actif.

## Notifications des alertes

Chaque utilisateur choisit ses canaux dans **Paramètres → Notifications**. Le bouton **Envoyer un test** vérifie la configuration.

### E-mails réels (Gmail) — dans l'application

Connecté en **administrateur**, ouvrez **Paramètres → E-mail (SMTP)** :

1. Activez la **validation en 2 étapes** du compte Google : https://myaccount.google.com/security
2. Créez un **mot de passe d'application** : https://myaccount.google.com/apppasswords
3. Saisissez l'adresse Gmail et les 16 lettres (les espaces sont retirés automatiquement). Gardez `smtp.gmail.com`, le port `587` et STARTTLS.
4. Cliquez sur **Enregistrer**, puis sur **Envoyer un e-mail de test**. En cas d'échec, la page affiche la cause.

Le mot de passe est **chiffré** dans la table `configuration_email`, avec une clé dérivée de `DJANGO_SECRET_KEY`. Il n'est jamais réaffiché.
⚠️ Si vous changez `DJANGO_SECRET_KEY`, ressaisissez le mot de passe.

En ligne de commande, le mot de passe est demandé au clavier et ne s'affiche pas :

```bat
python manage.py configurer_email --email votre.adresse@gmail.com --test votre.adresse@gmail.com
```

Autre possibilité : les variables `EMAIL_HOST`… du fichier `.env`. Elles ne servent que si rien n'est configuré dans l'application.
Sans configuration, les e-mails s'affichent dans la console du serveur.
Les e-mails d'alerte partent pour les niveaux **bas** et **haut**.

### Notifications sur le téléphone (ntfy)

1. Installez l'application gratuite **ntfy** (Play Store ou App Store). Aucun compte n'est nécessaire.
2. Dans SmartWater, ouvrez **Paramètres → Notifications** et activez « téléphone ». Un nom de sujet secret est proposé, par exemple `smartwater-1d57a53ed670`. Enregistrez.
3. Dans l'application ntfy, touchez **+** et abonnez-vous à ce même sujet.
4. Cliquez sur **Envoyer un test**.

Le téléphone reçoit alors toutes les alertes :
- bas : priorité maximale ;
- haut : priorité haute ;
- info : priorité normale.

⚠️ Sur ntfy.sh, toute personne qui connaît le nom du sujet peut lire les messages : gardez-le secret.
Pour plus de confidentialité, vous pouvez installer votre propre serveur ntfy et renseigner `NTFY_SERVEUR` et `NTFY_TOKEN`.

## Tests

```bat
python manage.py test tests
```

## Capteur conseillé

Le **HC-SR04** du cahier des charges convient pour une maquette. Il n'est pas étanche et l'humidité d'un réservoir l'abîme vite.
Pour un vrai réservoir, prenez un **JSN-SR04T** (étanche). Il a le même câblage TRIG/ECHO, et le firmware fonctionne sans modification.
Il a une zone morte d'environ 20–25 cm : placez-le au moins 25 cm au-dessus du niveau maximum.

L'ECHO de ces deux capteurs sort en 5 V. Mettez un pont diviseur 1 kΩ / 2 kΩ avant l'entrée GPIO 18 de l'ESP32.

---

# 🚀 Mise en ligne sur un serveur (VPS) avec Docker et un nom de domaine

Ce guide va du serveur vide jusqu'au site en **HTTPS** sur votre domaine, par exemple `https://smartwater.mondomaine.com`.
Remplacez partout `smartwater.mondomaine.com` par **votre** domaine et `203.0.113.10` par **l'adresse IP de votre serveur**.

## Ce qui tourne sur le serveur

```
Internet ──► Caddy (ports 80/443, HTTPS automatique Let's Encrypt)
                 └──► web : Django + gunicorn ──► db : MySQL 8.4 (non exposé)
ESP32 ──HTTPS──► Caddy ──► web  /api/mesures/
ESP32 ──MQTT (1883, mot de passe)──► mqtt : Mosquitto ──► mqtt_listener (Django) ──► db
```

| Service | Rôle |
|---|---|
| `db` | MySQL 8.4. Les données sont gardées dans le volume `db_data`. |
| `web` | L'application Django (gunicorn). Les migrations s'appliquent toutes seules au démarrage. |
| `mqtt` | Le broker Mosquitto. Il exige un identifiant et un mot de passe. |
| `mqtt_listener` | Reçoit les mesures MQTT SmartWater et les enregistre. |
| `mqtt_env_listener` | Reçoit les mesures MQTT Smart Environment (`smartwater/capteurs/env/...`). |
| `virtual_engine` | Fait tourner les capteurs virtuels Smart Environment en continu. |
| `openmeteo_sync` | Récupère toutes les 15 min les mesures Air et Météo d'Open-Meteo. |
| `caddy` | Le serveur web public : il obtient et renouvelle le certificat HTTPS tout seul. Il ne démarre qu'avec `--profile caddy` (laissez-le éteint si nginx occupe déjà les ports 80/443). |

## Prérequis

- Un VPS **Ubuntu 22.04 ou 24.04** (1 Go de RAM minimum, 2 Go conseillés), avec l'accès `root` en SSH.
- Un **nom de domaine** chez un registraire (OVH, Namecheap, Cloudflare, Gandi, LWS…).

## Étape 1 – Faire pointer le domaine vers le serveur (DNS)

Dans l'espace client de votre registraire, menu **Zone DNS**, ajoutez deux enregistrements :

| Type | Nom (sous-domaine) | Valeur | TTL |
|---|---|---|---|
| `A` | `smartwater` (ou `@` pour le domaine nu) | `203.0.113.10` | 300 |
| `A` | `www.smartwater` (ou `www`) | `203.0.113.10` | 300 |

- **Cloudflare :** mettez le nuage en **gris** (« DNS only ») pendant l'installation. Sinon, Caddy ne pourra pas obtenir son certificat.
- **Vérification :** depuis votre PC, la commande `nslookup smartwater.mondomaine.com` doit répondre avec l'IP du serveur. Cela prend de quelques minutes à quelques heures.

## Étape 2 – Se connecter au serveur et le préparer

```bash
ssh root@203.0.113.10

apt update && apt upgrade -y
apt install -y git ufw

# Pare-feu : SSH, web, et MQTT pour les ESP32
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw allow 1883/tcp
ufw --force enable
```

## Étape 3 – Installer Docker

```bash
curl -fsSL https://get.docker.com | sh
docker --version
docker compose version
```

## Étape 4 – Récupérer le projet

```bash
mkdir -p /opt && cd /opt
git clone https://github.com/dushimepaul-web/smartwater.git
cd smartwater
```

Le dépôt est privé ? GitHub vous demandera alors un identifiant et un **jeton personnel** (Settings → Developer settings → Personal access tokens) à la place du mot de passe.
Vous pouvez aussi envoyer le zip depuis votre PC avec `scp smartwater.zip root@203.0.113.10:/opt/`, puis `unzip`.

## Étape 5 – Créer le fichier de configuration `.env`

```bash
cp .env.production.example .env

# Générez trois secrets et notez-les :
openssl rand -hex 32   # -> DJANGO_SECRET_KEY
openssl rand -hex 16   # -> DB_PASSWORD
openssl rand -hex 16   # -> MYSQL_ROOT_PASSWORD
openssl rand -hex 12   # -> MQTT_PASSWORD

nano .env
```

Dans `nano`, remplacez :
- `smartwater.mondomaine.com` par votre domaine, **partout** (DOMAINE, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS, SITE_URL) ;
- `EMAIL_LETSENCRYPT` par votre adresse e-mail (Let's Encrypt vous prévient en cas de problème de certificat) ;
- toutes les valeurs `A_CHANGER…` par les secrets générés.

Enregistrez avec `Ctrl+O`, `Entrée`, puis quittez avec `Ctrl+X`. Protégez ensuite le fichier : `chmod 600 .env`.

⚠️ Ne changez plus `DJANGO_SECRET_KEY` ensuite : le mot de passe Gmail enregistré dans l'application est chiffré avec cette clé.

## Étape 6 – Construire et démarrer

```bash
docker compose --profile caddy up -d --build   # sans « --profile caddy » si nginx fait déjà le HTTPS
docker compose ps                 # tous les services doivent être "running" / "healthy"
docker compose logs -f web        # Ctrl+C pour quitter les journaux
```

Le premier démarrage prend 2 à 5 minutes (construction de l'image, initialisation de MySQL). Dans les journaux de `web`, vous devez voir « Base de données prête » puis les migrations.
Le certificat HTTPS arrive tout seul, à condition que le DNS pointe déjà vers le serveur. Pour suivre son obtention : `docker compose logs caddy`.

## Étape 7 – Créer le compte administrateur

```bash
docker compose exec web python manage.py createsuperuser
```

La commande vous demande l'adresse e-mail, le nom et le mot de passe. Le compte reçoit automatiquement le rôle **Administrateur**.

Ensuite, ouvrez **https://smartwater.mondomaine.com** et connectez-vous.

## Étape 8 – Configurer dans l'application

1. **Paramètres → E-mail (SMTP)** : entrez votre Gmail et le mot de passe d'application, cliquez sur **Enregistrer**, puis sur **Envoyer un e-mail de test**.
2. **Réservoirs → Ajouter** : créez le réservoir, puis notez la **clé d'API** du capteur.
3. **Paramètres → Notifications** : activez le téléphone (ntfy) et cliquez sur **Envoyer un test**.

## Étape 9 – Brancher l'ESP32 sur le serveur en ligne

Dans `firmware/esp32_smartwater/esp32_smartwater.ino` :

- **En HTTPS (conseillé) :**
  - `API_URL = "https://smartwater.mondomaine.com/api/mesures/"`
  - `API_KEY = "<clé du capteur>"`
- **En MQTT :**
  - décommentez `#define MODE_MQTT` et commentez `#define MODE_HTTP` ;
  - `MQTT_HOST = "smartwater.mondomaine.com"` ;
  - `MQTT_USER` et `MQTT_PASS` : les valeurs du `.env` du serveur ;
  - `ID_CAPTEUR` et `API_KEY` : ceux du capteur.

Téléversez le programme, puis ouvrez le moniteur série à 115200 bauds. Il doit afficher `HTTP 201`. Le tableau de bord se met alors à jour en direct.

Test sans ESP32, depuis n'importe quel PC :
```bash
curl -X POST https://smartwater.mondomaine.com/api/mesures/ -H "X-API-Key: <clé>" -H "Content-Type: application/json" -d "{\"distance_cm\": 40}"
```

## Utilisation au quotidien

| Action | Commande (dans `/opt/smartwater`) |
|---|---|
| Voir l'état des services | `docker compose ps` |
| Journaux (tous / un service) | `docker compose logs -f` · `docker compose logs -f mqtt_listener` |
| Redémarrer | `docker compose restart` |
| Arrêter / démarrer | `docker compose down` · `docker compose up -d` |
| Mettre à jour après un `git push` | `git pull && docker compose up -d --build` |
| Console Django | `docker compose exec web python manage.py shell` |
| Console MySQL | `docker compose exec db sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" smartwater'` |

`docker compose down` **ne supprime pas** les données : elles restent dans les volumes. Ne lancez **jamais** `docker compose down -v` : cette commande efface la base.

## Sauvegardes

```bash
chmod +x docker/sauvegarde.sh
./docker/sauvegarde.sh                       # crée sauvegardes/smartwater_AAAA-MM-JJ_HHMM.sql.gz

crontab -e                                   # sauvegarde automatique chaque nuit à 2 h :
0 2 * * * cd /opt/smartwater && ./docker/sauvegarde.sh >> sauvegardes/journal.log 2>&1
```

```bash
```

Pour restaurer une sauvegarde :
```bash
gunzip -c sauvegardes/smartwater_2026-11-26_0200.sql.gz | docker compose exec -T db sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" smartwater'
```

Copiez régulièrement le dossier `sauvegardes/` hors du serveur, par exemple avec `scp` vers votre PC.

## Dépannage

| Problème | Solution |
|---|---|
| Le site ne s'ouvre pas | `nslookup votre-domaine` doit donner l'IP du serveur. Vérifiez aussi `ufw status` (ports 80 et 443) et `docker compose logs caddy`. |
| Erreur de certificat HTTPS | DNS pas encore propagé, ou Cloudflare en orange : attendez ou passez-le en gris, puis lancez `docker compose restart caddy`. |
| « Bad Request (400) » | Le domaine manque dans `DJANGO_ALLOWED_HOSTS`. Corrigez `.env`, puis lancez `docker compose up -d`. |
| « CSRF verification failed » à la connexion | `DJANGO_CSRF_TRUSTED_ORIGINS` doit contenir `https://votre-domaine`. |
| `web` redémarre en boucle | `docker compose logs web`. La cause est souvent `DJANGO_SECRET_KEY` absente ou un mot de passe MySQL différent entre `.env` et la base déjà créée. |
| L'ESP32 reçoit `401` | Mauvaise clé d'API : copiez-la depuis **Réservoirs → Modifier**. |
| MQTT « not authorised » | `MQTT_USER` et `MQTT_PASSWORD` de l'ESP32 doivent être identiques à ceux du `.env`. |
| Les e-mails ne partent pas | **Paramètres → E-mail (SMTP) → Envoyer un e-mail de test** affiche la raison. Certains hébergeurs bloquent le port 587 : demandez au support de l'ouvrir. |
