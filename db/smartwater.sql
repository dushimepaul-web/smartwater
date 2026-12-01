-- =====================================================================
--  SmartWater IoT + Smart Environment – base de données MySQL
--  Régénéré le 01/12/2026 à partir des migrations Django (MariaDB 10.11, compatible MySQL 8).
--
--  SmartWater : roles, utilisateurs, reservoirs, capteurs, mesures, alertes,
--               configuration_email (secrets chiffrés).
--  Smart Environment (4 modules : Air, Météo, Niveau d'eau, Qualité de l'eau) :
--               env_modules, env_types_capteurs (dont CO2), env_emplacements, env_stations,
--               env_capteurs, env_mesures (message_id unique), env_scenarios (8),
--               env_sessions_simulation, env_regles_alertes, env_alertes
--               (occurrences, acquittement), env_journaux.
--  + tables techniques de Django (sessions, admin, migrations).
--
--  Méthode recommandée : créer une base vide `smartwater` puis lancer
--      python manage.py migrate
--      python manage.py init_donnees
--      python manage.py init_environnement
--  Ce script est équivalent (import possible via phpMyAdmin). Il contient :
--      - les rôles par défaut (admin, utilisateur, technicien)
--      - un compte admin@smartwater.local / SmartWater2026!  (mot de passe HACHÉ)
--      - un réservoir de démonstration et son capteur (relié au module Niveau d'eau)
--      - les 4 modules, 3 stations, 37 capteurs, 8 scénarios et 42 règles d'alerte
--  Pas de mesures : lancez `python manage.py moteur_virtuel` et `openmeteo_sync`.
--  Niveau (%) = (hauteur_cm - distance_cm) / hauteur_cm * 100
-- =====================================================================
CREATE DATABASE IF NOT EXISTS `smartwater` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `smartwater`;
/*M!999999\- enable the sandbox mode */ 

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `auth_group` WRITE;
/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `auth_group_permissions` WRITE;
/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=93 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES
(1,'Can add log entry',1,'add_logentry'),
(2,'Can change log entry',1,'change_logentry'),
(3,'Can delete log entry',1,'delete_logentry'),
(4,'Can view log entry',1,'view_logentry'),
(5,'Can add permission',3,'add_permission'),
(6,'Can change permission',3,'change_permission'),
(7,'Can delete permission',3,'delete_permission'),
(8,'Can view permission',3,'view_permission'),
(9,'Can add group',2,'add_group'),
(10,'Can change group',2,'change_group'),
(11,'Can delete group',2,'delete_group'),
(12,'Can view group',2,'view_group'),
(13,'Can add content type',4,'add_contenttype'),
(14,'Can change content type',4,'change_contenttype'),
(15,'Can delete content type',4,'delete_contenttype'),
(16,'Can view content type',4,'view_contenttype'),
(17,'Can add session',5,'add_session'),
(18,'Can change session',5,'change_session'),
(19,'Can delete session',5,'delete_session'),
(20,'Can view session',5,'view_session'),
(21,'Can add rôle',6,'add_role'),
(22,'Can change rôle',6,'change_role'),
(23,'Can delete rôle',6,'delete_role'),
(24,'Can view rôle',6,'view_role'),
(25,'Can add utilisateur',7,'add_utilisateur'),
(26,'Can change utilisateur',7,'change_utilisateur'),
(27,'Can delete utilisateur',7,'delete_utilisateur'),
(28,'Can view utilisateur',7,'view_utilisateur'),
(29,'Can add réservoir',10,'add_reservoir'),
(30,'Can change réservoir',10,'change_reservoir'),
(31,'Can delete réservoir',10,'delete_reservoir'),
(32,'Can view réservoir',10,'view_reservoir'),
(33,'Can add capteur',8,'add_capteur'),
(34,'Can change capteur',8,'change_capteur'),
(35,'Can delete capteur',8,'delete_capteur'),
(36,'Can view capteur',8,'view_capteur'),
(37,'Can add mesure',9,'add_mesure'),
(38,'Can change mesure',9,'change_mesure'),
(39,'Can delete mesure',9,'delete_mesure'),
(40,'Can view mesure',9,'view_mesure'),
(41,'Can add alerte',11,'add_alerte'),
(42,'Can change alerte',11,'change_alerte'),
(43,'Can delete alerte',11,'delete_alerte'),
(44,'Can view alerte',11,'view_alerte'),
(45,'Can add configuration e-mail',12,'add_configurationemail'),
(46,'Can change configuration e-mail',12,'change_configurationemail'),
(47,'Can delete configuration e-mail',12,'delete_configurationemail'),
(48,'Can view configuration e-mail',12,'view_configurationemail'),
(49,'Can add emplacement',15,'add_emplacement'),
(50,'Can change emplacement',15,'change_emplacement'),
(51,'Can delete emplacement',15,'delete_emplacement'),
(52,'Can view emplacement',15,'view_emplacement'),
(53,'Can add module environnemental',18,'add_moduleenvironnemental'),
(54,'Can change module environnemental',18,'change_moduleenvironnemental'),
(55,'Can delete module environnemental',18,'delete_moduleenvironnemental'),
(56,'Can view module environnemental',18,'view_moduleenvironnemental'),
(57,'Can add capteur environnemental',14,'add_capteurenvironnemental'),
(58,'Can change capteur environnemental',14,'change_capteurenvironnemental'),
(59,'Can delete capteur environnemental',14,'delete_capteurenvironnemental'),
(60,'Can view capteur environnemental',14,'view_capteurenvironnemental'),
(61,'Can add scénario de simulation',20,'add_scenariosimulation'),
(62,'Can change scénario de simulation',20,'change_scenariosimulation'),
(63,'Can delete scénario de simulation',20,'delete_scenariosimulation'),
(64,'Can view scénario de simulation',20,'view_scenariosimulation'),
(65,'Can add session de simulation',21,'add_sessionsimulation'),
(66,'Can change session de simulation',21,'change_sessionsimulation'),
(67,'Can delete session de simulation',21,'delete_sessionsimulation'),
(68,'Can view session de simulation',21,'view_sessionsimulation'),
(69,'Can add journal système',16,'add_journalsysteme'),
(70,'Can change journal système',16,'change_journalsysteme'),
(71,'Can delete journal système',16,'delete_journalsysteme'),
(72,'Can view journal système',16,'view_journalsysteme'),
(73,'Can add station environnementale',22,'add_stationenvironnementale'),
(74,'Can change station environnementale',22,'change_stationenvironnementale'),
(75,'Can delete station environnementale',22,'delete_stationenvironnementale'),
(76,'Can view station environnementale',22,'view_stationenvironnementale'),
(77,'Can add type de capteur',23,'add_typecapteur'),
(78,'Can change type de capteur',23,'change_typecapteur'),
(79,'Can delete type de capteur',23,'delete_typecapteur'),
(80,'Can view type de capteur',23,'view_typecapteur'),
(81,'Can add règle d\'alerte',19,'add_reglealerte'),
(82,'Can change règle d\'alerte',19,'change_reglealerte'),
(83,'Can delete règle d\'alerte',19,'delete_reglealerte'),
(84,'Can view règle d\'alerte',19,'view_reglealerte'),
(85,'Can add mesure environnementale',17,'add_mesureenvironnementale'),
(86,'Can change mesure environnementale',17,'change_mesureenvironnementale'),
(87,'Can delete mesure environnementale',17,'delete_mesureenvironnementale'),
(88,'Can view mesure environnementale',17,'view_mesureenvironnementale'),
(89,'Can add alerte environnementale',13,'add_alerteenvironnementale'),
(90,'Can change alerte environnementale',13,'change_alerteenvironnementale'),
(91,'Can delete alerte environnementale',13,'delete_alerteenvironnementale'),
(92,'Can view alerte environnementale',13,'view_alerteenvironnementale');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `capteurs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `capteurs` (
  `id_capteur` int(11) NOT NULL AUTO_INCREMENT,
  `modele` varchar(50) NOT NULL,
  `hauteur_cm` double NOT NULL,
  `statut` varchar(20) NOT NULL,
  `cle_api` varchar(64) NOT NULL,
  `frequence_envoi_s` int(10) unsigned NOT NULL CHECK (`frequence_envoi_s` >= 0),
  `derniere_communication` datetime(6) DEFAULT NULL,
  `id_reservoir` int(11) NOT NULL,
  PRIMARY KEY (`id_capteur`),
  UNIQUE KEY `cle_api` (`cle_api`),
  KEY `capteurs_id_reservoir_a48782e1_fk_reservoirs_id_reservoir` (`id_reservoir`),
  CONSTRAINT `capteurs_id_reservoir_a48782e1_fk_reservoirs_id_reservoir` FOREIGN KEY (`id_reservoir`) REFERENCES `reservoirs` (`id_reservoir`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `capteurs` WRITE;
/*!40000 ALTER TABLE `capteurs` DISABLE KEYS */;
INSERT INTO `capteurs` VALUES
(1,'HC-SR04',100,'hors_ligne','b8a3d71b2ecb40cc029e1767f81d0b02b8517910',10,NULL,1);
/*!40000 ALTER TABLE `capteurs` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `configuration_email`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `configuration_email` (
  `id_configuration` int(11) NOT NULL AUTO_INCREMENT,
  `actif` tinyint(1) NOT NULL,
  `hote` varchar(150) NOT NULL,
  `port` int(10) unsigned NOT NULL CHECK (`port` >= 0),
  `securite` varchar(10) NOT NULL,
  `utilisateur` varchar(150) NOT NULL,
  `mot_de_passe` longtext NOT NULL,
  `expediteur` varchar(100) NOT NULL,
  `date_modification` datetime(6) NOT NULL,
  `modifie_par` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_configuration`),
  KEY `configuration_email_modifie_par_15855c46_fk_utilisate` (`modifie_par`),
  CONSTRAINT `configuration_email_modifie_par_15855c46_fk_utilisate` FOREIGN KEY (`modifie_par`) REFERENCES `utilisateurs` (`id_utilisateur`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `configuration_email` WRITE;
/*!40000 ALTER TABLE `configuration_email` DISABLE KEYS */;
/*!40000 ALTER TABLE `configuration_email` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_utilisateurs_id_utilisateur` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_utilisateurs_id_utilisateur` FOREIGN KEY (`user_id`) REFERENCES `utilisateurs` (`id_utilisateur`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES
(7,'accounts','utilisateur'),
(1,'admin','logentry'),
(11,'alertes','alerte'),
(2,'auth','group'),
(3,'auth','permission'),
(4,'contenttypes','contenttype'),
(13,'environnement','alerteenvironnementale'),
(14,'environnement','capteurenvironnemental'),
(15,'environnement','emplacement'),
(16,'environnement','journalsysteme'),
(17,'environnement','mesureenvironnementale'),
(18,'environnement','moduleenvironnemental'),
(19,'environnement','reglealerte'),
(20,'environnement','scenariosimulation'),
(21,'environnement','sessionsimulation'),
(22,'environnement','stationenvironnementale'),
(23,'environnement','typecapteur'),
(12,'parametres','configurationemail'),
(8,'reservoirs','capteur'),
(9,'reservoirs','mesure'),
(10,'reservoirs','reservoir'),
(6,'roles','role'),
(5,'sessions','session');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=32 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES
(1,'roles','0001_initial','2026-12-01 12:20:58.736747'),
(2,'accounts','0001_initial','2026-12-01 12:20:58.752716'),
(3,'accounts','0002_notifications_telephone','2026-12-01 12:20:58.763370'),
(4,'accounts','0003_verification_email','2026-12-01 12:20:58.795880'),
(5,'contenttypes','0001_initial','2026-12-01 12:20:58.804133'),
(6,'admin','0001_initial','2026-12-01 12:20:58.820368'),
(7,'admin','0002_logentry_remove_auto_add','2026-12-01 12:20:58.824603'),
(8,'admin','0003_logentry_add_action_flag_choices','2026-12-01 12:20:58.829465'),
(9,'reservoirs','0001_initial','2026-12-01 12:20:58.878950'),
(10,'alertes','0001_initial','2026-12-01 12:20:58.894082'),
(11,'contenttypes','0002_remove_content_type_name','2026-12-01 12:20:58.918395'),
(12,'auth','0001_initial','2026-12-01 12:20:58.972747'),
(13,'auth','0002_alter_permission_name_max_length','2026-12-01 12:20:58.987387'),
(14,'auth','0003_alter_user_email_max_length','2026-12-01 12:20:58.990762'),
(15,'auth','0004_alter_user_username_opts','2026-12-01 12:20:58.994355'),
(16,'auth','0005_alter_user_last_login_null','2026-12-01 12:20:58.998087'),
(17,'auth','0006_require_contenttypes_0002','2026-12-01 12:20:58.998993'),
(18,'auth','0007_alter_validators_add_error_messages','2026-12-01 12:20:59.002331'),
(19,'auth','0008_alter_user_username_max_length','2026-12-01 12:20:59.005733'),
(20,'auth','0009_alter_user_last_name_max_length','2026-12-01 12:20:59.010380'),
(21,'auth','0010_alter_group_name_max_length','2026-12-01 12:20:59.019773'),
(22,'auth','0011_update_proxy_permissions','2026-12-01 12:20:59.028120'),
(23,'auth','0012_alter_user_first_name_max_length','2026-12-01 12:20:59.031451'),
(24,'environnement','0001_initial','2026-12-01 12:20:59.332432'),
(25,'environnement','0002_alter_capteurenvironnemental_source_and_more','2026-12-01 12:20:59.356513'),
(26,'environnement','0003_co2_scenarios_alertes_message_id','2026-12-01 12:20:59.515839'),
(27,'parametres','0001_configuration_email','2026-12-01 12:20:59.537531'),
(28,'parametres','0002_liaison_thingspeak','2026-12-01 12:20:59.559319'),
(29,'parametres','0003_delete_liaisonthingspeak','2026-12-01 12:20:59.561955'),
(30,'roles','0002_roles_par_defaut','2026-12-01 12:20:59.580719'),
(31,'sessions','0001_initial','2026-12-01 12:20:59.587537');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_alertes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_alertes` (
  `id_alerte` int(11) NOT NULL AUTO_INCREMENT,
  `niveau` varchar(10) NOT NULL,
  `message` varchar(255) NOT NULL,
  `valeur` double DEFAULT NULL,
  `statut` varchar(10) NOT NULL,
  `cle_dedup` varchar(180) NOT NULL,
  `date_alerte` datetime(6) NOT NULL,
  `date_resolution` datetime(6) DEFAULT NULL,
  `id_capteur` int(11) DEFAULT NULL,
  `id_module` int(11) DEFAULT NULL,
  `id_regle` int(11) DEFAULT NULL,
  `id_station` int(11) DEFAULT NULL,
  `acquittee_par` int(11) DEFAULT NULL,
  `date_acquittement` datetime(6) DEFAULT NULL,
  `derniere_occurrence` datetime(6) DEFAULT NULL,
  `nb_occurrences` int(10) unsigned NOT NULL CHECK (`nb_occurrences` >= 0),
  `resolue_par` int(11) DEFAULT NULL,
  `seuil` double DEFAULT NULL,
  PRIMARY KEY (`id_alerte`),
  KEY `env_alertes_id_capteur_8322ce6f_fk_env_capteurs_id_capteur` (`id_capteur`),
  KEY `env_alertes_id_module_b4488587_fk_env_modules_id_module` (`id_module`),
  KEY `env_alertes_id_regle_0476ed5b_fk_env_regles_alertes_id_regle` (`id_regle`),
  KEY `env_alertes_id_station_9476d06f_fk_env_stations_id_station` (`id_station`),
  KEY `env_alertes_cle_dedup_e1d00c2e` (`cle_dedup`),
  KEY `env_alertes_date_alerte_0300e9b8` (`date_alerte`),
  KEY `idx_env_alerte_statut_niveau` (`statut`,`niveau`),
  KEY `env_alertes_acquittee_par_7af2c94e_fk_utilisate` (`acquittee_par`),
  KEY `env_alertes_resolue_par_998674ac_fk_utilisateurs_id_utilisateur` (`resolue_par`),
  CONSTRAINT `env_alertes_acquittee_par_7af2c94e_fk_utilisate` FOREIGN KEY (`acquittee_par`) REFERENCES `utilisateurs` (`id_utilisateur`),
  CONSTRAINT `env_alertes_id_capteur_8322ce6f_fk_env_capteurs_id_capteur` FOREIGN KEY (`id_capteur`) REFERENCES `env_capteurs` (`id_capteur`),
  CONSTRAINT `env_alertes_id_module_b4488587_fk_env_modules_id_module` FOREIGN KEY (`id_module`) REFERENCES `env_modules` (`id_module`),
  CONSTRAINT `env_alertes_id_regle_0476ed5b_fk_env_regles_alertes_id_regle` FOREIGN KEY (`id_regle`) REFERENCES `env_regles_alertes` (`id_regle`),
  CONSTRAINT `env_alertes_id_station_9476d06f_fk_env_stations_id_station` FOREIGN KEY (`id_station`) REFERENCES `env_stations` (`id_station`),
  CONSTRAINT `env_alertes_resolue_par_998674ac_fk_utilisateurs_id_utilisateur` FOREIGN KEY (`resolue_par`) REFERENCES `utilisateurs` (`id_utilisateur`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_alertes` WRITE;
/*!40000 ALTER TABLE `env_alertes` DISABLE KEYS */;
/*!40000 ALTER TABLE `env_alertes` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_capteurs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_capteurs` (
  `id_capteur` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(60) NOT NULL,
  `nom` varchar(120) NOT NULL,
  `source` varchar(10) NOT NULL,
  `etat` varchar(10) NOT NULL,
  `frequence_mesure_s` int(10) unsigned NOT NULL CHECK (`frequence_mesure_s` >= 0),
  `derniere_transmission` datetime(6) DEFAULT NULL,
  `valeur_actuelle` double DEFAULT NULL,
  `unite` varchar(20) NOT NULL,
  `seuil_min` double DEFAULT NULL,
  `seuil_max` double DEFAULT NULL,
  `cle_api` varchar(64) NOT NULL,
  `parametres` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`parametres`)),
  `date_creation` datetime(6) NOT NULL,
  `id_module` int(11) NOT NULL,
  `id_station` int(11) NOT NULL,
  `id_type` int(11) NOT NULL,
  PRIMARY KEY (`id_capteur`),
  UNIQUE KEY `code` (`code`),
  UNIQUE KEY `cle_api` (`cle_api`),
  KEY `env_capteurs_id_station_d87f6091_fk_env_stations_id_station` (`id_station`),
  KEY `env_capteurs_id_type_b4cfc468_fk_env_types_capteurs_id_type` (`id_type`),
  KEY `idx_env_capteur_module_etat` (`id_module`,`etat`),
  CONSTRAINT `env_capteurs_id_module_88971b6b_fk_env_modules_id_module` FOREIGN KEY (`id_module`) REFERENCES `env_modules` (`id_module`),
  CONSTRAINT `env_capteurs_id_station_d87f6091_fk_env_stations_id_station` FOREIGN KEY (`id_station`) REFERENCES `env_stations` (`id_station`),
  CONSTRAINT `env_capteurs_id_type_b4cfc468_fk_env_types_capteurs_id_type` FOREIGN KEY (`id_type`) REFERENCES `env_types_capteurs` (`id_type`)
) ENGINE=InnoDB AUTO_INCREMENT=38 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_capteurs` WRITE;
/*!40000 ALTER TABLE `env_capteurs` DISABLE KEYS */;
INSERT INTO `env_capteurs` VALUES
(1,'buj-centre-pm25','Particules PM2.5 – Station Centre-ville','API','actif',900,NULL,NULL,'µg/m³',NULL,35,'33dad1bb17aa26f0647b8412f032866948efafaa','{}','2026-12-01 12:21:00.776020',1,1,1),
(2,'buj-centre-pm10','Particules PM10 – Station Centre-ville','API','actif',900,NULL,NULL,'µg/m³',NULL,80,'8a46c601111f2db185b7335b71e6ce8b2e50d003','{}','2026-12-01 12:21:00.777202',1,1,2),
(3,'buj-centre-aqi','Indice de qualité de l\'air (AQI) – Station Centre-ville','API','actif',900,NULL,NULL,'indice',NULL,100,'a55497e0f8b9eafce2a8b7cf04120b737749add4','{}','2026-12-01 12:21:00.778653',1,1,3),
(4,'buj-centre-co2','Dioxyde de carbone (CO₂) – Station Centre-ville','API','actif',900,NULL,NULL,'ppm',NULL,1000,'17d8ab9202406e24282eb394a6ab91c21d2c4bdc','{}','2026-12-01 12:21:00.779890',1,1,4),
(5,'buj-centre-ozone','Ozone (O₃) – Station Centre-ville','API','actif',900,NULL,NULL,'µg/m³',NULL,100,'2212639a2fe3b9b08dc9f7ed18e9631fecc4ce6f','{}','2026-12-01 12:21:00.780981',1,1,5),
(6,'buj-centre-temperature_ext','Température extérieure – Station Centre-ville','API','actif',900,NULL,NULL,'°C',15,32,'2180dc33a836f48c75097a383d2cd5f298872170','{}','2026-12-01 12:21:00.782103',4,1,13),
(7,'buj-centre-humidite_ext','Humidité extérieure – Station Centre-ville','API','actif',900,NULL,NULL,'%',25,90,'98fb1254f1a2426a50d86e881bc555c4f2d5a4e9','{}','2026-12-01 12:21:00.783244',4,1,14),
(8,'buj-centre-pression','Pression atmosphérique – Station Centre-ville','API','actif',900,NULL,NULL,'hPa',980,1045,'4c0876f00142a66294dbf2febdb77cae7cb93ea6','{}','2026-12-01 12:21:00.784343',4,1,15),
(9,'buj-centre-pluie','Intensité des précipitations – Station Centre-ville','API','actif',900,NULL,NULL,'mm/h',NULL,10,'9ea0d3131764681c363058909b35ce59c572fd1f','{}','2026-12-01 12:21:00.785412',4,1,16),
(10,'buj-centre-vent','Vitesse du vent – Station Centre-ville','API','actif',900,NULL,NULL,'km/h',NULL,40,'ae39c299de24d6aa5bf8773051c2ce8b1878403a','{}','2026-12-01 12:21:00.786503',4,1,17),
(11,'buj-rohero-niveau_eau','Niveau d\'eau – Station Rohero','SIMULATED','actif',10,NULL,NULL,'%',25,90,'7285ab89244a1daa6d1d7f6d7844444cd69d1029','{\"capacite_litres\": 1000, \"hauteur_cm\": 120}','2026-12-01 12:21:00.787542',2,2,6),
(12,'buj-rohero-volume_eau','Volume d\'eau – Station Rohero','SIMULATED','actif',10,NULL,NULL,'L',NULL,NULL,'75b6e46b716bd5308dc5fd8b93aa2b832a3b27ae','{\"capacite_litres\": 1000, \"hauteur_cm\": 120}','2026-12-01 12:21:00.788675',2,2,7),
(13,'buj-rohero-distance_eau','Distance capteur-surface – Station Rohero','SIMULATED','actif',10,NULL,NULL,'cm',NULL,NULL,'3203091233d3737c1bdd41e7f1a0347e2d31a5f2','{\"capacite_litres\": 1000, \"hauteur_cm\": 120}','2026-12-01 12:21:00.789753',2,2,8),
(14,'buj-rohero-ph','pH de l\'eau – Station Rohero','SIMULATED','actif',10,NULL,NULL,'pH',6.5,8.5,'41eee377faad25fa185b81407a3089f00c7e1b56','{}','2026-12-01 12:21:00.790811',3,2,9),
(15,'buj-rohero-turbidite','Turbidité – Station Rohero','SIMULATED','actif',10,NULL,NULL,'NTU',NULL,10,'4abdbe9f7ecfb137698796f7a39d55478bfb3e7f','{}','2026-12-01 12:21:00.791863',3,2,10),
(16,'buj-rohero-temperature_eau','Température de l\'eau – Station Rohero','SIMULATED','actif',10,NULL,NULL,'°C',12,32,'0a8a0938d694ba97ba0011c3dd16572dd9f71774','{}','2026-12-01 12:21:00.792951',3,2,11),
(17,'buj-rohero-conductivite','Conductivité électrique – Station Rohero','SIMULATED','actif',10,NULL,NULL,'µS/cm',NULL,1000,'a87c07d2ee9514ff850773f9407952f9926d31b2','{}','2026-12-01 12:21:00.794019',3,2,12),
(18,'buj-kinindo-pm25','Particules PM2.5 – Station Kinindo','API','actif',900,NULL,NULL,'µg/m³',NULL,35,'2eb366c9fd51882103799e2a4cc5cd11240e9d36','{}','2026-12-01 12:21:00.795061',1,3,1),
(19,'buj-kinindo-pm10','Particules PM10 – Station Kinindo','API','actif',900,NULL,NULL,'µg/m³',NULL,80,'dc018e3762d366f8ccf5df9307967ff3813b30d4','{}','2026-12-01 12:21:00.796205',1,3,2),
(20,'buj-kinindo-aqi','Indice de qualité de l\'air (AQI) – Station Kinindo','API','actif',900,NULL,NULL,'indice',NULL,100,'ebe8727f860f0f9e71dff75b75b1bdd4f369fbc5','{}','2026-12-01 12:21:00.797421',1,3,3),
(21,'buj-kinindo-co2','Dioxyde de carbone (CO₂) – Station Kinindo','API','actif',900,NULL,NULL,'ppm',NULL,1000,'0c48a766fb5bc94695b5d0bf30e1eca340b70104','{}','2026-12-01 12:21:00.798617',1,3,4),
(22,'buj-kinindo-ozone','Ozone (O₃) – Station Kinindo','API','actif',900,NULL,NULL,'µg/m³',NULL,100,'27d155af2db548a27375ca0535ab4ca846ddf3aa','{}','2026-12-01 12:21:00.801019',1,3,5),
(23,'buj-kinindo-niveau_eau','Niveau d\'eau – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'%',25,90,'0069c07ec98349017c9d834791828ef7355e1d8f','{\"capacite_litres\": 1500, \"hauteur_cm\": 120}','2026-12-01 12:21:00.803231',2,3,6),
(24,'buj-kinindo-volume_eau','Volume d\'eau – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'L',NULL,NULL,'77fdc07cfc1233e2d1efa6688fdd33d120ebc225','{\"capacite_litres\": 1500, \"hauteur_cm\": 120}','2026-12-01 12:21:00.805461',2,3,7),
(25,'buj-kinindo-distance_eau','Distance capteur-surface – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'cm',NULL,NULL,'bfe6df2c81610fdcf1a3d9fe5f1ce2f298801774','{\"capacite_litres\": 1500, \"hauteur_cm\": 120}','2026-12-01 12:21:00.807714',2,3,8),
(26,'buj-kinindo-ph','pH de l\'eau – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'pH',6.5,8.5,'84b149e634ce842a8526412c8d4c8eb499a9551c','{}','2026-12-01 12:21:00.809851',3,3,9),
(27,'buj-kinindo-turbidite','Turbidité – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'NTU',NULL,10,'dd3caebaa0a4410290003191c8a0503d6c144727','{}','2026-12-01 12:21:00.812083',3,3,10),
(28,'buj-kinindo-temperature_eau','Température de l\'eau – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'°C',12,32,'5f835e9bbf30a4ba2ccd4ffa961e11f32a6dfbf4','{}','2026-12-01 12:21:00.814137',3,3,11),
(29,'buj-kinindo-conductivite','Conductivité électrique – Station Kinindo','SIMULATED','actif',10,NULL,NULL,'µS/cm',NULL,1000,'70b010d167adcb585b0af5e284fe96f86996edf1','{}','2026-12-01 12:21:00.816202',3,3,12),
(30,'buj-kinindo-temperature_ext','Température extérieure – Station Kinindo','API','actif',900,NULL,NULL,'°C',15,32,'d821d6b1313420068a8c68553877db12c2421489','{}','2026-12-01 12:21:00.818347',4,3,13),
(31,'buj-kinindo-humidite_ext','Humidité extérieure – Station Kinindo','API','actif',900,NULL,NULL,'%',25,90,'b2ae148622225c1701e00f7cb8983b4ecbcc047e','{}','2026-12-01 12:21:00.820639',4,3,14),
(32,'buj-kinindo-pression','Pression atmosphérique – Station Kinindo','API','actif',900,NULL,NULL,'hPa',980,1045,'657350e6013ef732d5a63099c45ff159734f4a3b','{}','2026-12-01 12:21:00.822720',4,3,15),
(33,'buj-kinindo-pluie','Intensité des précipitations – Station Kinindo','API','actif',900,NULL,NULL,'mm/h',NULL,10,'f01230e5a4287be406cf595f3f4668708210b261','{}','2026-12-01 12:21:00.824856',4,3,16),
(34,'buj-kinindo-vent','Vitesse du vent – Station Kinindo','API','actif',900,NULL,NULL,'km/h',NULL,40,'eafe006549258abf5d1cc95964cab62b2fa5f2b1','{}','2026-12-01 12:21:00.827069',4,3,17),
(35,'sw-1-distance_eau','Distance capteur-surface – Réservoir Principal','REAL','actif',10,NULL,NULL,'cm',NULL,NULL,'cd2c42473aafd53754182a65595286040fa972d9','{\"capteur_smartwater\": 1, \"capacite_litres\": 1000, \"hauteur_cm\": 100.0}','2026-12-01 12:21:00.911164',2,4,8),
(36,'sw-1-niveau_eau','Niveau d\'eau – Réservoir Principal','REAL','actif',10,NULL,NULL,'%',25,90,'1ea2e771c09b02eb8b90af27c0273cfdcf6c9b6f','{\"capteur_smartwater\": 1, \"capacite_litres\": 1000, \"hauteur_cm\": 100.0}','2026-12-01 12:21:00.912934',2,4,6),
(37,'sw-1-volume_eau','Volume d\'eau – Réservoir Principal','REAL','actif',10,NULL,NULL,'L',NULL,NULL,'40c3e47aca822e9a6958c8ec1d22b10195270868','{\"capteur_smartwater\": 1, \"capacite_litres\": 1000, \"hauteur_cm\": 100.0}','2026-12-01 12:21:00.914433',2,4,7);
/*!40000 ALTER TABLE `env_capteurs` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_emplacements`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_emplacements` (
  `id_emplacement` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(120) NOT NULL,
  `ville` varchar(120) NOT NULL,
  `pays` varchar(120) NOT NULL,
  `latitude` decimal(9,6) DEFAULT NULL,
  `longitude` decimal(9,6) DEFAULT NULL,
  `description` varchar(255) NOT NULL,
  `est_fictif` tinyint(1) NOT NULL,
  PRIMARY KEY (`id_emplacement`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_emplacements` WRITE;
/*!40000 ALTER TABLE `env_emplacements` DISABLE KEYS */;
INSERT INTO `env_emplacements` VALUES
(1,'Station Centre-ville – emplacement','Bujumbura','Burundi',-3.382000,29.361000,'Station fictive du centre administratif',1),
(2,'Station Rohero – emplacement','Bujumbura','Burundi',-3.375000,29.365000,'Station fictive résidentielle de Rohero',1),
(3,'Station Kinindo – emplacement','Bujumbura','Burundi',-3.410000,29.355000,'Station fictive de démonstration à Kinindo',1),
(4,'Réservoir Principal – réservoir SmartWater','','Burundi',NULL,NULL,'Bâtiment A - cave',0);
/*!40000 ALTER TABLE `env_emplacements` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_modules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_modules` (
  `id_module` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(30) NOT NULL,
  `nom` varchar(80) NOT NULL,
  `description` varchar(255) NOT NULL,
  `icone` varchar(60) NOT NULL,
  `couleur` varchar(20) NOT NULL,
  `ordre` smallint(5) unsigned NOT NULL CHECK (`ordre` >= 0),
  PRIMARY KEY (`id_module`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_modules` WRITE;
/*!40000 ALTER TABLE `env_modules` DISABLE KEYS */;
INSERT INTO `env_modules` VALUES
(1,'air','Qualité de l\'air','Particules fines, CO₂, ozone et indice de qualité de l\'air','bi-wind','#0d6efd',1),
(2,'eau_niveau','Niveau d\'eau','Réservoirs, remplissage, vidange et débordement','bi-droplet','#0dcaf0',2),
(3,'eau_qualite','Qualité de l\'eau','pH, turbidité, température et conductivité','bi-droplet-half','#20c997',3),
(4,'meteo','Météorologie','Pression, pluie, vent et conditions extérieures','bi-cloud-sun','#6f42c1',4);
/*!40000 ALTER TABLE `env_modules` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_regles_alertes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_regles_alertes` (
  `id_regle` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(150) NOT NULL,
  `operateur` varchar(2) NOT NULL,
  `seuil` double NOT NULL,
  `duree_s` int(10) unsigned NOT NULL CHECK (`duree_s` >= 0),
  `niveau` varchar(10) NOT NULL,
  `message` varchar(255) NOT NULL,
  `actif` tinyint(1) NOT NULL,
  `date_creation` datetime(6) NOT NULL,
  `id_capteur` int(11) DEFAULT NULL,
  `id_module` int(11) DEFAULT NULL,
  `id_type` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_regle`),
  KEY `env_regles_alertes_id_capteur_df594422_fk_env_capte` (`id_capteur`),
  KEY `env_regles_alertes_id_module_c5f119ff_fk_env_modules_id_module` (`id_module`),
  KEY `env_regles_alertes_id_type_5e77135b_fk_env_types` (`id_type`),
  CONSTRAINT `env_regles_alertes_id_capteur_df594422_fk_env_capte` FOREIGN KEY (`id_capteur`) REFERENCES `env_capteurs` (`id_capteur`),
  CONSTRAINT `env_regles_alertes_id_module_c5f119ff_fk_env_modules_id_module` FOREIGN KEY (`id_module`) REFERENCES `env_modules` (`id_module`),
  CONSTRAINT `env_regles_alertes_id_type_5e77135b_fk_env_types` FOREIGN KEY (`id_type`) REFERENCES `env_types_capteurs` (`id_type`)
) ENGINE=InnoDB AUTO_INCREMENT=43 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_regles_alertes` WRITE;
/*!40000 ALTER TABLE `env_regles_alertes` DISABLE KEYS */;
INSERT INTO `env_regles_alertes` VALUES
(1,'Particules PM2.5 élevé','>=',35,0,'warning','Particules PM2.5 au-dessus du seuil normal',1,'2026-12-01 12:21:00.840639',NULL,1,1),
(2,'Particules PM2.5 critique haut','>=',75,0,'critical','Particules PM2.5 à un niveau critique',1,'2026-12-01 12:21:00.842198',NULL,1,1),
(3,'Particules PM10 élevé','>=',80,0,'warning','Particules PM10 au-dessus du seuil normal',1,'2026-12-01 12:21:00.843779',NULL,1,2),
(4,'Particules PM10 critique haut','>=',150,0,'critical','Particules PM10 à un niveau critique',1,'2026-12-01 12:21:00.845296',NULL,1,2),
(5,'Indice de qualité de l\'air (AQI) élevé','>=',100,0,'warning','Indice de qualité de l\'air (AQI) au-dessus du seuil normal',1,'2026-12-01 12:21:00.846719',NULL,1,3),
(6,'Indice de qualité de l\'air (AQI) critique haut','>=',200,0,'critical','Indice de qualité de l\'air (AQI) à un niveau critique',1,'2026-12-01 12:21:00.848221',NULL,1,3),
(7,'Dioxyde de carbone (CO₂) élevé','>=',1000,0,'warning','Dioxyde de carbone (CO₂) au-dessus du seuil normal',1,'2026-12-01 12:21:00.849784',NULL,1,4),
(8,'Dioxyde de carbone (CO₂) critique haut','>=',2000,0,'critical','Dioxyde de carbone (CO₂) à un niveau critique',1,'2026-12-01 12:21:00.851292',NULL,1,4),
(9,'Ozone (O₃) élevé','>=',100,0,'warning','Ozone (O₃) au-dessus du seuil normal',1,'2026-12-01 12:21:00.852715',NULL,1,5),
(10,'Ozone (O₃) critique haut','>=',180,0,'critical','Ozone (O₃) à un niveau critique',1,'2026-12-01 12:21:00.854083',NULL,1,5),
(11,'Niveau d\'eau élevé','>=',90,0,'warning','Niveau d\'eau au-dessus du seuil normal',1,'2026-12-01 12:21:00.855535',NULL,2,6),
(12,'Niveau d\'eau critique haut','>=',97,0,'critical','Niveau d\'eau à un niveau critique',1,'2026-12-01 12:21:00.857033',NULL,2,6),
(13,'Niveau d\'eau bas','<=',25,0,'warning','Niveau d\'eau sous le seuil normal',1,'2026-12-01 12:21:00.858447',NULL,2,6),
(14,'Niveau d\'eau critique bas','<=',10,0,'critical','Niveau d\'eau à un niveau critique bas',1,'2026-12-01 12:21:00.859949',NULL,2,6),
(15,'pH de l\'eau élevé','>=',8.5,0,'warning','pH de l\'eau au-dessus du seuil normal',1,'2026-12-01 12:21:00.863214',NULL,3,9),
(16,'pH de l\'eau critique haut','>=',9.5,0,'critical','pH de l\'eau à un niveau critique',1,'2026-12-01 12:21:00.864740',NULL,3,9),
(17,'pH de l\'eau bas','<=',6.5,0,'warning','pH de l\'eau sous le seuil normal',1,'2026-12-01 12:21:00.866219',NULL,3,9),
(18,'pH de l\'eau critique bas','<=',5.5,0,'critical','pH de l\'eau à un niveau critique bas',1,'2026-12-01 12:21:00.867834',NULL,3,9),
(19,'Turbidité élevé','>=',10,0,'warning','Turbidité au-dessus du seuil normal',1,'2026-12-01 12:21:00.869385',NULL,3,10),
(20,'Turbidité critique haut','>=',30,0,'critical','Turbidité à un niveau critique',1,'2026-12-01 12:21:00.870829',NULL,3,10),
(21,'Température de l\'eau élevé','>=',32,0,'warning','Température de l\'eau au-dessus du seuil normal',1,'2026-12-01 12:21:00.872324',NULL,3,11),
(22,'Température de l\'eau critique haut','>=',40,0,'critical','Température de l\'eau à un niveau critique',1,'2026-12-01 12:21:00.873766',NULL,3,11),
(23,'Température de l\'eau bas','<=',12,0,'warning','Température de l\'eau sous le seuil normal',1,'2026-12-01 12:21:00.875219',NULL,3,11),
(24,'Température de l\'eau critique bas','<=',5,0,'critical','Température de l\'eau à un niveau critique bas',1,'2026-12-01 12:21:00.876679',NULL,3,11),
(25,'Conductivité électrique élevé','>=',1000,0,'warning','Conductivité électrique au-dessus du seuil normal',1,'2026-12-01 12:21:00.878115',NULL,3,12),
(26,'Conductivité électrique critique haut','>=',2000,0,'critical','Conductivité électrique à un niveau critique',1,'2026-12-01 12:21:00.879578',NULL,3,12),
(27,'Température extérieure élevé','>=',32,0,'warning','Température extérieure au-dessus du seuil normal',1,'2026-12-01 12:21:00.881039',NULL,4,13),
(28,'Température extérieure critique haut','>=',40,0,'critical','Température extérieure à un niveau critique',1,'2026-12-01 12:21:00.882488',NULL,4,13),
(29,'Température extérieure bas','<=',15,0,'warning','Température extérieure sous le seuil normal',1,'2026-12-01 12:21:00.883678',NULL,4,13),
(30,'Température extérieure critique bas','<=',8,0,'critical','Température extérieure à un niveau critique bas',1,'2026-12-01 12:21:00.885081',NULL,4,13),
(31,'Humidité extérieure élevé','>=',90,0,'warning','Humidité extérieure au-dessus du seuil normal',1,'2026-12-01 12:21:00.886374',NULL,4,14),
(32,'Humidité extérieure critique haut','>=',98,0,'critical','Humidité extérieure à un niveau critique',1,'2026-12-01 12:21:00.887768',NULL,4,14),
(33,'Humidité extérieure bas','<=',25,0,'warning','Humidité extérieure sous le seuil normal',1,'2026-12-01 12:21:00.889202',NULL,4,14),
(34,'Humidité extérieure critique bas','<=',10,0,'critical','Humidité extérieure à un niveau critique bas',1,'2026-12-01 12:21:00.890704',NULL,4,14),
(35,'Pression atmosphérique élevé','>=',1045,0,'warning','Pression atmosphérique au-dessus du seuil normal',1,'2026-12-01 12:21:00.892388',NULL,4,15),
(36,'Pression atmosphérique critique haut','>=',1070,0,'critical','Pression atmosphérique à un niveau critique',1,'2026-12-01 12:21:00.893800',NULL,4,15),
(37,'Pression atmosphérique bas','<=',980,0,'warning','Pression atmosphérique sous le seuil normal',1,'2026-12-01 12:21:00.895161',NULL,4,15),
(38,'Pression atmosphérique critique bas','<=',950,0,'critical','Pression atmosphérique à un niveau critique bas',1,'2026-12-01 12:21:00.896449',NULL,4,15),
(39,'Intensité des précipitations élevé','>=',10,0,'warning','Intensité des précipitations au-dessus du seuil normal',1,'2026-12-01 12:21:00.897680',NULL,4,16),
(40,'Intensité des précipitations critique haut','>=',50,0,'critical','Intensité des précipitations à un niveau critique',1,'2026-12-01 12:21:00.899789',NULL,4,16),
(41,'Vitesse du vent élevé','>=',40,0,'warning','Vitesse du vent au-dessus du seuil normal',1,'2026-12-01 12:21:00.901664',NULL,4,17),
(42,'Vitesse du vent critique haut','>=',80,0,'critical','Vitesse du vent à un niveau critique',1,'2026-12-01 12:21:00.903017',NULL,4,17);
/*!40000 ALTER TABLE `env_regles_alertes` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_scenarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_scenarios` (
  `id_scenario` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(50) NOT NULL,
  `nom` varchar(120) NOT NULL,
  `description` longtext NOT NULL,
  `parametres` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`parametres`)),
  `duree_s` int(10) unsigned NOT NULL CHECK (`duree_s` >= 0),
  `est_systeme` tinyint(1) NOT NULL,
  `actif` tinyint(1) NOT NULL,
  `id_module` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_scenario`),
  UNIQUE KEY `code` (`code`),
  KEY `env_scenarios_id_module_7522fbf2_fk_env_modules_id_module` (`id_module`),
  CONSTRAINT `env_scenarios_id_module_7522fbf2_fk_env_modules_id_module` FOREIGN KEY (`id_module`) REFERENCES `env_modules` (`id_module`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_scenarios` WRITE;
/*!40000 ALTER TABLE `env_scenarios` DISABLE KEYS */;
INSERT INTO `env_scenarios` VALUES
(1,'normal','Environnement normal','Conditions environnementales stables et réalistes.','{\"facteurs\": {}, \"offsets\": {}, \"volatilite\": 1.0, \"pluie\": 0.0, \"vent\": 0.0, \"message\": \"Conditions environnementales normales\"}',0,1,1,NULL),
(2,'pollution_air','Pollution de l\'air','Pic de pollution : PM2.5, PM10, CO₂ et ozone en hausse.','{\"facteurs\": {\"pm25\": 2.2, \"pm10\": 2.0}, \"offsets\": {\"pm25\": 45, \"pm10\": 70, \"co2\": 650, \"ozone\": 70}, \"volatilite\": 1.4, \"pluie\": 0.0, \"vent\": -4.0, \"api_simules\": [\"pm25\", \"pm10\", \"aqi\", \"co2\", \"ozone\"], \"message\": \"Pic de pollution de l\'air simul\\u00e9\"}',0,1,1,1),
(3,'fortes_pluies','Fortes pluies','Fortes précipitations, baisse de pression et montée du niveau d\'eau.','{\"facteurs\": {}, \"offsets\": {\"niveau_eau\": 25, \"volume_eau\": 350, \"distance_eau\": -30, \"pression\": -9, \"humidite_ext\": 18, \"temperature_ext\": -4, \"turbidite\": 12}, \"volatilite\": 1.2, \"pluie\": 22.0, \"vent\": 14.0, \"api_simules\": [\"pluie\", \"pression\", \"humidite_ext\", \"temperature_ext\", \"vent\"], \"message\": \"Fortes pluies simul\\u00e9es\"}',0,1,1,4),
(4,'risque_inondation','Risque de montée des eaux','Pluie forte et montée rapide du niveau des eaux.','{\"facteurs\": {\"niveau_eau\": 1.0}, \"offsets\": {\"niveau_eau\": 38, \"volume_eau\": 600, \"distance_eau\": -45}, \"volatilite\": 1.3, \"pluie\": 16.0, \"vent\": 12.0, \"api_simules\": [\"pluie\", \"vent\"], \"message\": \"Mont\\u00e9e rapide du niveau des eaux simul\\u00e9e\"}',0,1,1,2),
(5,'penurie_eau','Pénurie d\'eau','Baisse progressive du niveau des réservoirs.','{\"facteurs\": {}, \"offsets\": {\"niveau_eau\": -45, \"volume_eau\": -700, \"distance_eau\": 55}, \"volatilite\": 0.8, \"pluie\": 0.0, \"vent\": 2.0, \"message\": \"P\\u00e9nurie d\'eau simul\\u00e9e\"}',0,1,1,2),
(6,'contamination_eau','Contamination de l\'eau','pH, turbidité et conductivité anormaux.','{\"facteurs\": {}, \"offsets\": {\"ph\": -1.6, \"turbidite\": 38, \"conductivite\": 720, \"temperature_eau\": 3}, \"volatilite\": 1.5, \"pluie\": 0.0, \"vent\": 0.0, \"message\": \"D\\u00e9gradation simul\\u00e9e de la qualit\\u00e9 de l\'eau\"}',0,1,1,3),
(7,'panne_capteur','Panne d\'un capteur','Trois capteurs cessent de transmettre.','{\"facteurs\": {}, \"offsets\": {}, \"volatilite\": 1.0, \"pluie\": 0.0, \"vent\": 0.0, \"pannes\": 3, \"message\": \"Panne de capteurs simul\\u00e9e\"}',0,1,1,NULL),
(8,'personnalise','Scénario personnalisé','Scénario défini manuellement par l\'administrateur.','{\"facteurs\": {}, \"offsets\": {}, \"volatilite\": 1.2, \"pluie\": 0.0, \"vent\": 0.0, \"message\": \"Sc\\u00e9nario personnalis\\u00e9\"}',0,1,1,NULL);
/*!40000 ALTER TABLE `env_scenarios` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_sessions_simulation`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_sessions_simulation` (
  `id_session` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(150) NOT NULL,
  `etat` varchar(20) NOT NULL,
  `intervalle_s` int(10) unsigned NOT NULL CHECK (`intervalle_s` >= 0),
  `facteur_vitesse` double NOT NULL,
  `parametres` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`parametres`)),
  `message` varchar(255) NOT NULL,
  `date_debut` datetime(6) DEFAULT NULL,
  `date_fin` datetime(6) DEFAULT NULL,
  `date_creation` datetime(6) NOT NULL,
  `demarree_par` int(11) DEFAULT NULL,
  `id_scenario` int(11) NOT NULL,
  PRIMARY KEY (`id_session`),
  KEY `env_sessions_simulat_demarree_par_585ff495_fk_utilisate` (`demarree_par`),
  KEY `env_sessions_simulat_id_scenario_6ab9807d_fk_env_scena` (`id_scenario`),
  CONSTRAINT `env_sessions_simulat_demarree_par_585ff495_fk_utilisate` FOREIGN KEY (`demarree_par`) REFERENCES `utilisateurs` (`id_utilisateur`),
  CONSTRAINT `env_sessions_simulat_id_scenario_6ab9807d_fk_env_scena` FOREIGN KEY (`id_scenario`) REFERENCES `env_scenarios` (`id_scenario`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_sessions_simulation` WRITE;
/*!40000 ALTER TABLE `env_sessions_simulation` DISABLE KEYS */;
/*!40000 ALTER TABLE `env_sessions_simulation` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_stations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_stations` (
  `id_station` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(50) NOT NULL,
  `nom` varchar(120) NOT NULL,
  `statut` varchar(20) NOT NULL,
  `description` varchar(255) NOT NULL,
  `date_creation` datetime(6) NOT NULL,
  `id_emplacement` int(11) NOT NULL,
  PRIMARY KEY (`id_station`),
  UNIQUE KEY `code` (`code`),
  KEY `env_stations_id_emplacement_9eac5c30_fk_env_empla` (`id_emplacement`),
  CONSTRAINT `env_stations_id_emplacement_9eac5c30_fk_env_empla` FOREIGN KEY (`id_emplacement`) REFERENCES `env_emplacements` (`id_emplacement`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_stations` WRITE;
/*!40000 ALTER TABLE `env_stations` DISABLE KEYS */;
INSERT INTO `env_stations` VALUES
(1,'buj-centre','Station Centre-ville','active','Station fictive du centre administratif','2026-12-01 12:21:00.770235',1),
(2,'buj-rohero','Station Rohero','active','Station fictive résidentielle de Rohero','2026-12-01 12:21:00.772670',2),
(3,'buj-kinindo','Station Kinindo','active','Station fictive de démonstration à Kinindo','2026-12-01 12:21:00.774822',3),
(4,'sw-reservoir-1','Réservoir Réservoir Principal','active','Réservoir réel suivi par SmartWater (ESP32)','2026-12-01 12:21:00.908390',4);
/*!40000 ALTER TABLE `env_stations` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `env_types_capteurs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_types_capteurs` (
  `id_type` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(50) NOT NULL,
  `nom` varchar(100) NOT NULL,
  `unite` varchar(20) NOT NULL,
  `description` varchar(255) NOT NULL,
  `icone` varchar(60) NOT NULL,
  `min_physique` double NOT NULL,
  `max_physique` double NOT NULL,
  `valeur_initiale` double NOT NULL,
  `seuil_bas_normal` double DEFAULT NULL,
  `seuil_haut_normal` double DEFAULT NULL,
  `seuil_critique_bas` double DEFAULT NULL,
  `seuil_critique_haut` double DEFAULT NULL,
  `precision` smallint(5) unsigned NOT NULL CHECK (`precision` >= 0),
  `id_module` int(11) NOT NULL,
  PRIMARY KEY (`id_type`),
  UNIQUE KEY `code` (`code`),
  KEY `env_types_capteurs_id_module_22aa1cb7_fk_env_modules_id_module` (`id_module`),
  CONSTRAINT `env_types_capteurs_id_module_22aa1cb7_fk_env_modules_id_module` FOREIGN KEY (`id_module`) REFERENCES `env_modules` (`id_module`)
) ENGINE=InnoDB AUTO_INCREMENT=18 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `env_types_capteurs` WRITE;
/*!40000 ALTER TABLE `env_types_capteurs` DISABLE KEYS */;
INSERT INTO `env_types_capteurs` VALUES
(1,'pm25','Particules PM2.5','µg/m³','','bi-layers',0,500,15,NULL,35,NULL,75,1,1),
(2,'pm10','Particules PM10','µg/m³','','bi-layers-half',0,600,30,NULL,80,NULL,150,1,1),
(3,'aqi','Indice de qualité de l\'air (AQI)','indice','','bi-speedometer2',0,500,40,NULL,100,NULL,200,0,1),
(4,'co2','Dioxyde de carbone (CO₂)','ppm','','bi-cloud-fog2',300,5000,420,NULL,1000,NULL,2000,0,1),
(5,'ozone','Ozone (O₃)','µg/m³','','bi-cloud-haze',0,500,30,NULL,100,NULL,180,0,1),
(6,'niveau_eau','Niveau d\'eau','%','','bi-droplet',0,100,60,25,90,10,97,1,2),
(7,'volume_eau','Volume d\'eau','L','','bi-cup-straw',0,100000,600,NULL,NULL,NULL,NULL,0,2),
(8,'distance_eau','Distance capteur-surface','cm','','bi-arrows-vertical',0,500,48,NULL,NULL,NULL,NULL,1,2),
(9,'ph','pH de l\'eau','pH','','bi-droplet-half',0,14,7.2,6.5,8.5,5.5,9.5,2,3),
(10,'turbidite','Turbidité','NTU','','bi-water',0,1000,5,NULL,10,NULL,30,1,3),
(11,'temperature_eau','Température de l\'eau','°C','','bi-thermometer-water',-5,50,23,12,32,5,40,1,3),
(12,'conductivite','Conductivité électrique','µS/cm','','bi-lightning-charge',0,5000,450,NULL,1000,NULL,2000,0,3),
(13,'temperature_ext','Température extérieure','°C','','bi-thermometer-sun',-10,55,24,15,32,8,40,1,4),
(14,'humidite_ext','Humidité extérieure','%','','bi-cloud-drizzle',0,100,70,25,90,10,98,1,4),
(15,'pression','Pression atmosphérique','hPa','','bi-speedometer',850,1100,1013,980,1045,950,1070,1,4),
(16,'pluie','Intensité des précipitations','mm/h','','bi-cloud-rain-heavy',0,200,0,NULL,10,NULL,50,1,4),
(17,'vent','Vitesse du vent','km/h','','bi-wind',0,200,10,NULL,40,NULL,80,1,4);
/*!40000 ALTER TABLE `env_types_capteurs` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `reservoirs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `reservoirs` (
  `id_reservoir` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(100) NOT NULL,
  `emplacement` varchar(150) DEFAULT NULL,
  `capacite_litres` int(10) unsigned NOT NULL CHECK (`capacite_litres` >= 0),
  `seuil_bas` double NOT NULL,
  `seuil_haut` double NOT NULL,
  `id_utilisateur` int(11) NOT NULL,
  PRIMARY KEY (`id_reservoir`),
  KEY `reservoirs_id_utilisateur_0d4bcb84_fk_utilisate` (`id_utilisateur`),
  CONSTRAINT `reservoirs_id_utilisateur_0d4bcb84_fk_utilisate` FOREIGN KEY (`id_utilisateur`) REFERENCES `utilisateurs` (`id_utilisateur`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `reservoirs` WRITE;
/*!40000 ALTER TABLE `reservoirs` DISABLE KEYS */;
INSERT INTO `reservoirs` VALUES
(1,'Réservoir Principal','Bâtiment A - cave',1000,20,85,1);
/*!40000 ALTER TABLE `reservoirs` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `roles` (
  `id_role` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(30) NOT NULL,
  `libelle` varchar(60) NOT NULL,
  `description` varchar(255) NOT NULL,
  `est_administrateur` tinyint(1) NOT NULL,
  `date_creation` datetime(6) NOT NULL,
  PRIMARY KEY (`id_role`),
  UNIQUE KEY `nom` (`nom`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `roles` WRITE;
/*!40000 ALTER TABLE `roles` DISABLE KEYS */;
INSERT INTO `roles` VALUES
(1,'admin','Administrateur','Accès complet au système',1,'2026-12-01 12:20:59.577904'),
(2,'utilisateur','Utilisateur','Consulte et gère ses propres réservoirs',0,'2026-12-01 12:20:59.579397'),
(3,'technicien','Technicien','Installe et entretient les capteurs de ses réservoirs',0,'2026-12-01 12:21:00.059591');
/*!40000 ALTER TABLE `roles` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `utilisateurs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `utilisateurs` (
  `id_utilisateur` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(100) NOT NULL,
  `email` varchar(150) NOT NULL,
  `mot_de_passe` varchar(255) NOT NULL,
  `actif` tinyint(1) NOT NULL,
  `derniere_connexion` datetime(6) DEFAULT NULL,
  `date_creation` datetime(6) NOT NULL,
  `notif_email` tinyint(1) NOT NULL,
  `notif_push` tinyint(1) NOT NULL,
  `notif_son` tinyint(1) NOT NULL,
  `id_role` int(11) NOT NULL,
  `ntfy_topic` varchar(64) NOT NULL,
  `email_verifie` tinyint(1) NOT NULL,
  `otp_code` varchar(128) NOT NULL,
  `otp_expire` datetime(6) DEFAULT NULL,
  `otp_tentatives` smallint(5) unsigned NOT NULL CHECK (`otp_tentatives` >= 0),
  PRIMARY KEY (`id_utilisateur`),
  UNIQUE KEY `email` (`email`),
  KEY `utilisateurs_id_role_7ea69c33_fk_roles_id_role` (`id_role`),
  CONSTRAINT `utilisateurs_id_role_7ea69c33_fk_roles_id_role` FOREIGN KEY (`id_role`) REFERENCES `roles` (`id_role`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `utilisateurs` WRITE;
/*!40000 ALTER TABLE `utilisateurs` DISABLE KEYS */;
INSERT INTO `utilisateurs` VALUES
(1,'Administrateur','admin@smartwater.local','pbkdf2_sha256$1500000$6WxCUHV4VA0Ga147BMhV41$6jGg+x0yIJ01XJ2aHM78hM5HJiWp0nOvSZIEoqyfg0M=',1,NULL,'2026-12-01 12:21:00.321152',1,0,0,1,'',1,'',NULL,0);
/*!40000 ALTER TABLE `utilisateurs` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

/*M!999999\- enable the sandbox mode */ 

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `mesures`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `mesures` (
  `id_mesure` bigint(20) NOT NULL AUTO_INCREMENT,
  `distance_cm` double NOT NULL,
  `niveau_pct` double NOT NULL,
  `date_mesure` datetime(6) NOT NULL,
  `id_capteur` int(11) NOT NULL,
  PRIMARY KEY (`id_mesure`),
  KEY `mesures_date_mesure_08e85282` (`date_mesure`),
  KEY `idx_mesure_capteur_date` (`id_capteur`,`date_mesure`),
  CONSTRAINT `mesures_id_capteur_a3a21cf0_fk_capteurs_id_capteur` FOREIGN KEY (`id_capteur`) REFERENCES `capteurs` (`id_capteur`)
) ENGINE=InnoDB AUTO_INCREMENT=673 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `env_mesures`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_mesures` (
  `id_mesure` bigint(20) NOT NULL AUTO_INCREMENT,
  `valeur` double NOT NULL,
  `unite` varchar(20) NOT NULL,
  `source` varchar(10) NOT NULL,
  `qualite` varchar(10) NOT NULL,
  `date_mesure` datetime(6) NOT NULL,
  `meta` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`meta`)),
  `id_capteur` int(11) NOT NULL,
  `id_session` int(11) DEFAULT NULL,
  `message_id` varchar(64) DEFAULT NULL,
  PRIMARY KEY (`id_mesure`),
  UNIQUE KEY `message_id` (`message_id`),
  KEY `env_mesures_id_session_06173b77_fk_env_sessi` (`id_session`),
  KEY `env_mesures_date_mesure_72cbcf8b` (`date_mesure`),
  KEY `idx_env_mesure_capteur_date` (`id_capteur`,`date_mesure`),
  KEY `idx_env_mesure_date` (`date_mesure`),
  CONSTRAINT `env_mesures_id_capteur_9014559b_fk_env_capteurs_id_capteur` FOREIGN KEY (`id_capteur`) REFERENCES `env_capteurs` (`id_capteur`),
  CONSTRAINT `env_mesures_id_session_06173b77_fk_env_sessi` FOREIGN KEY (`id_session`) REFERENCES `env_sessions_simulation` (`id_session`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `env_journaux`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `env_journaux` (
  `id_journal` bigint(20) NOT NULL AUTO_INCREMENT,
  `date` datetime(6) NOT NULL,
  `niveau` varchar(10) NOT NULL,
  `categorie` varchar(40) NOT NULL,
  `message` varchar(255) NOT NULL,
  `details` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`details`)),
  `id_capteur` int(11) DEFAULT NULL,
  `id_utilisateur` int(11) DEFAULT NULL,
  `id_session` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_journal`),
  KEY `env_journaux_id_capteur_22768e49_fk_env_capteurs_id_capteur` (`id_capteur`),
  KEY `env_journaux_id_utilisateur_2f448dc1_fk_utilisate` (`id_utilisateur`),
  KEY `env_journaux_id_session_d279a948_fk_env_sessi` (`id_session`),
  KEY `env_journaux_date_b84e2df2` (`date`),
  CONSTRAINT `env_journaux_id_capteur_22768e49_fk_env_capteurs_id_capteur` FOREIGN KEY (`id_capteur`) REFERENCES `env_capteurs` (`id_capteur`),
  CONSTRAINT `env_journaux_id_session_d279a948_fk_env_sessi` FOREIGN KEY (`id_session`) REFERENCES `env_sessions_simulation` (`id_session`),
  CONSTRAINT `env_journaux_id_utilisateur_2f448dc1_fk_utilisate` FOREIGN KEY (`id_utilisateur`) REFERENCES `utilisateurs` (`id_utilisateur`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `alertes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `alertes` (
  `id_alerte` int(11) NOT NULL AUTO_INCREMENT,
  `type` varchar(20) NOT NULL,
  `message` varchar(255) NOT NULL,
  `lue` tinyint(1) NOT NULL,
  `date_alerte` datetime(6) NOT NULL,
  `id_reservoir` int(11) NOT NULL,
  PRIMARY KEY (`id_alerte`),
  KEY `alertes_id_reservoir_99581c7e_fk_reservoirs_id_reservoir` (`id_reservoir`),
  CONSTRAINT `alertes_id_reservoir_99581c7e_fk_reservoirs_id_reservoir` FOREIGN KEY (`id_reservoir`) REFERENCES `reservoirs` (`id_reservoir`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

