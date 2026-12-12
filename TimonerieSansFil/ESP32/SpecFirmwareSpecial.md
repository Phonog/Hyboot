# Cahier des charges : firmware ESP32-C3 et librairie STM32

Projet Hyboot, sous-projet Timonerie sans fil

| | |
|---|---|
| Objet | Liaison SPI ↔ UDP entre le STM32 et l'ESP32-C3 de la carte Inkplate 6Motion |
| Remplace | Le firmware SPI-AT fourni par Espressif |
| Statut | **Version reformatée, en cours de révision.** Remise en forme de `SpecFirmwareSpecial.txt`, sans changement de décision de conception |
| Source de vérité | Ce fichier, une fois validé |

**Lecture des marques :**

- `E1` à `E13` reprennent la numérotation des exigences de la version d'origine (§5, points 1/ à 13/).
- **⚠ Qn** signale un point ambigu, incohérent ou manquant à trancher. Le détail et les propositions sont dans la revue (`Revue-Hyboot.md`). La liste est au §10.
- Les passages marqués « interprétation » ne sont pas écrits tels quels dans la version d'origine : ils sont à confirmer.

---

## 1. Objectif

Le sous-projet Timonerie sans fil utilise un module d'affichage e-ink **Inkplate 6Motion** (société Soldered). Il comporte :

- un **STM32H743ZIT6** qui commande l'affichage et offre les entrées-sorties vers le monde extérieur ;
- un module **ESP32-C3** qui gère la communication Wi-Fi.

> ⚠ **Q15** : la référence du STM32 diffère selon les documents (« STM32H473 » dans le cahier d'origine, « STM32F743 » dans l'Architecture Console Mobile). Elle est à vérifier sur la fiche du fabricant.

Pendant le développement, la communication STM32 ↔ ESP32 s'est révélée peu fiable : elle bloque souvent de façon fatale, ce qui est incompatible avec une télécommande de bateau. Une longue analyse n'a pas permis de corriger le défaut. Cela a fait suspecter la spécification SPI-AT d'Espressif elle-même.

**Décision :** abandonner SPI-AT (protocole universel) et le remplacer par un firmware ESP32 dédié à Hyboot, accompagné d'une librairie de communication spécifique côté STM32.

Ce document précise les exigences des deux logiciels :

1. le **firmware ESP32** ;
2. la **librairie STM32**.

---

## 2. Environnement d'utilisation

- La timonerie sans fil communique avec le reste du bateau par **trames UDP en Wi-Fi**.
- Le bateau comporte un **routeur-modem Teltonika RUT901** (les procédures de test parlent d'un RUT900 « ou équivalent », voir Q15) qui relie le réseau Ethernet interne et le Wi-Fi.
- La timonerie dialogue avec la **carte passerelle**, qui interagit avec tout le reste du bateau.
- Les données échangées sont **uniquement des états**. La machine d'état de la passerelle est télécommandée par la timonerie, qui n'est qu'un terminal.
- Conséquence : la perte d'une trame UDP n'a **aucun impact logique**, seulement temporel.

---

## 3. Protocole UDP avec la passerelle

### 3.1 Paramètres

| Élément | Valeur |
|---|---|
| Trame d'état (passerelle → timonerie) | 44 octets |
| Trame de commande (timonerie → passerelle) | 22 octets |
| Adresse de la passerelle | 192.168.17.80, port 8001 |
| Adresse d'émission hors connexion | 192.168.17.255 (adresse de diffusion du sous-réseau, depuis le port 8001) |
| Port d'écoute de la timonerie | 9002 |
| Période d'émission de la passerelle (hors connexion, ou sans commande reçue) | 1,5 s |
| Temporisation de relance de la timonerie | 1 s |
| Temporisation de déconnexion (côté timonerie et côté passerelle) | 3 s |

> ⚠ **Q15** : le cahier d'origine écrit « adresse multicast (192.168.17.255) ». Une adresse multicast est dans la plage 224.0.0.0 à 239.255.255.255. 192.168.17.255 est l'adresse de **diffusion** (broadcast) du sous-réseau, en supposant un masque /24 (c'est celui qu'utilise `SimulateurHyboot.py`).

### 3.2 Déroulement

1. **Hors connexion**, la passerelle émet une trame d'état de 44 octets toutes les 1,5 s vers 192.168.17.255, depuis son port 8001.
2. La timonerie, au démarrage, écoute ce sous-réseau sur le port 9002. À réception d'une trame **valide**, elle émet sa trame de commande de 22 octets vers 192.168.17.80, port 8001.
3. La passerelle reçoit la commande, l'interprète, **passe à l'état connecté** et répond par une trame d'état vers l'adresse IP de la timonerie, qu'elle connaît désormais, port 9002.
4. La timonerie reçoit la trame d'état et y répond ; le dialogue continue indéfiniment.
5. Côté timonerie : si rien n'est reçu pendant **1 s**, elle réémet sa trame de commande, puis chaque seconde jusqu'à réception d'une trame d'état. Après **3 s** sans réponse, elle se déconnecte et passe en erreur.
6. Côté passerelle : sans commande reçue pendant **1,5 s**, elle répète la trame d'état vers la timonerie. Si **3 s** après la dernière trame reçue elle n'a toujours rien reçu, elle repasse en mode déconnecté et émet à nouveau vers l'adresse de diffusion toutes les 1,5 s.
7. Le routeur modem auquel la timonerie sans fil est connecté émet en permanence, toutes les 0.5 s, une trame UDP de 16 octets vers l'adresse de diffusion, port 9003. De ce fait l'ESP32 ne reçoit pas ce trafic et la timonerie n'en est pas affectée sauf pour des considérations d'encombrement temporel.

> ⚠ **Q9** : `SimulateurHyboot.py` simule aussi un second flux UDP de « surveillance » (12 octets, port 9003, toutes les 0,5 s, vers l'adresse de diffusion). Le cahier d'origine ne le mentionne pas. Il faut dire si l'ESP32 doit le relayer.

---

## 4. Répartition des responsabilités (interprétation)

Le cahier d'origine demande une recopie brute des trames UDP et des échanges cadencés par le STM32. On en déduit la répartition suivante, **à confirmer** :

| Fonction | Côté |
|---|---|
| Machine d'état du protocole UDP (connexion, relances 1 s, déconnexion 3 s) | STM32 (application) |
| Validité du contenu des trames de 44 et 22 octets | STM32 (application) |
| Association Wi-Fi, obtention de l'adresse IP, sockets UDP | ESP32 |
| Copie brute des datagrammes dans les trames SPI, et inversement | ESP32 |
| Contrôle d'intégrité des trames SPI (CRC8) | Les deux côtés |
| Protection des tampons contre les accès concurrents | Les deux côtés |

---

## 5. Architecture applicative

### 5.1 Côté STM32

- Les trames de données sont deux **unions** contenant une structure de données et un tableau d'octets : **44 octets** pour l'état, **22 octets** pour la commande. L'application manipule ces deux structures.
- La librairie de communication **transfère par SPI** le tableau d'octets de commande et **reçoit par SPI** le tableau d'octets d'état.
- Des mécanismes de protection adéquats sont nécessaires : la transmission UDP n'est pas synchrone avec la génération et l'utilisation des données par l'application.
- Le transfert SPI se fait **en DMA**.
- **PA15** est configurée en entrée logique avec pull-up. Elle reçoit le signal de donnée disponible de l'ESP32.

### 5.2 Côté ESP32

- Chaque trame UDP reçue est **recopiée brute** dans le tampon de trame SPI. Ce tampon est complété par la longueur et l'octet SPEC, et le CRC est calculé puis placé juste après la fin de la donnée.
- L'ESP32 met alors à `true` le **flag de donnée disponible**, recopié sur la sortie **IO3** (`true` = niveau bas).
- L'ESP32 détecte le cycle de transmission par le signal **Enable** (sélection de l'esclave SPI).
- À la fin de la transmission, le tampon SPI contient la trame de commande. L'ESP32 la dépouille immédiatement, l'émet en UDP vers l'adresse de la passerelle, remet le flag à `false` ; PA15 repasse à haut.
- Si **plusieurs trames UDP** arrivent avant qu'une séquence de lecture SPI ait eu lieu, **la plus récente écrase les plus anciennes**. Un **double tampon commutable** et des **sections critiques** sont nécessaires à cet endroit.

### 5.3 Séquence d'un échange

1. L'ESP32 reçoit une trame UDP, prépare le tampon SPI et abaisse IO3.
2. Le STM32 voit PA15 à bas, met à jour le tampon de commande et lance le transfert SPI (DMA).
3. L'échange est full duplex : la commande part vers l'ESP32 pendant que l'état arrive.
4. À la fin du transfert, le STM32 copie la trame d'état reçue dans l'union de 44 octets.
5. L'ESP32 émet la commande en UDP, puis relève IO3.

> ⚠ **Q1** : cette séquence est événementielle (le STM32 déclenche l'échange quand PA15 passe à bas). Les exigences E6 et E10 décrivent au contraire une **cadence fixe** pilotée par le STM32, avec des paquets vides quand il n'y a rien à dire. Les deux descriptions doivent être réconciliées. Cas à couvrir : une commande de paramétrage, ou une relance de commande après 1 s sans réponse, doit pouvoir partir sans attendre PA15.

> ⚠ **Q5** : l'interface SPI physique n'est pas définie (mode CPOL/CPHA, fréquence, ordre des bits, polarité du Enable, broches). Voir §10.

---

## 6. Format des trames SPI

Le SPI est full duplex : à chaque échange, **64 octets** circulent dans chaque sens simultanément (E3, E8).

| Octet | Contenu | Remarque |
|---|---|---|
| 0 | **LEN** : nombre d'octets de donnée utile | 0 à 61 |
| 1 | **SPEC** : octet de spécification | Valeurs au §7 |
| 2 à 1+LEN | **Donnée utile** | Absente si LEN = 0 |
| 2+LEN | **CRC8** | Calculé sur les octets 0 à 1+LEN |
| suivants jusqu'à 63 | Zéros | Remplissage |

Longueur totale 64 octets, donc **donnée utile ≤ 61 octets**. Les trames de 44 et 22 octets y tiennent.

**Paquet vide :** si LEN = 0, le paquet est vide. Cela permet de maintenir une cadence fixe si nécessaire, qu'il y ait ou non des données à transmettre. L'octet SPEC reste valide. Exemple : relecture du mot d'état/erreur ou requête pour avoir le RSSI.

**Exception :** dans le sens ESP32 → STM32, si LEN = 1 et SPEC = `0x80`, la donnée est le **RSSI** et non un paquet UDP.

### CRC8 (E12)

- Algorithme **CRC-8, polynôme 0x07, valeur initiale 0x00**.
- Calculé sur tous les octets qui le précèdent : LEN, SPEC, données utiles.
- Toute trame reçue avec un CRC faux est **ignorée**, des deux côtés.
- Si un ordre de transmission arrive alors qu'aucune trame valide n'est disponible, l'ESP32 émet une **trame vide** (LEN = 0) en respectant la structure, sans donnée.

> ⚠ **Q7** : une trame de 64 octets entièrement à zéro est une trame **valide** (LEN = 0, SPEC = 0, CRC = 0x00). Un ESP32 muet ou en reset qui renvoie des zéros n'est donc pas détecté. Une proposition (compteur de séquence ou CRC initialisé à autre chose que 0) figure dans la revue.

Vecteurs de test (voir l'annexe).

---

## 7. Octet SPEC

### 7.1 Du STM32 vers l'ESP32

| SPEC | Signification |
|---|---|
| `0x00` | Paquet vide, cadencement |
| `0x01` | Paramètre SSID |
| `0x02` | Paramètre mot de passe, limité à 61 caractères |
| `0x03` | Paramètre IP / ports, **à définir** (Q4) |
| `0x10` | Trame de données UDP à émettre |
| `0x20` | Ordre de connexion |
| `0x21` | Ordre de déconnexion |
| `0x30` | Acquittement de la dernière erreur : cette erreur disparaît du paquet retourné par l'ESP32 |
| `0x80` | Demande de lecture du RSSI |
| `0xA5` | Ordre de réinitialisation |

D'autres commandes pourront être ajoutées si le besoin apparaît.

### 7.2 De l'ESP32 vers le STM32

Tout paquet de longueur non nulle contient des données reçues par UDP, sauf si SPEC = `0x80` (LEN = 1, la donnée est le RSSI).

*Interprétation : les codes ci-dessous sont portés par l'octet SPEC (Q2).*

**États :**

| Code | Signification |
|---|---|
| 0 | Déconnecté |
| 1 | Connexion en cours |
| 2 | Connecté |
| 3 | Déconnexion en cours |

**Erreurs.** Elles sont **persistantes** : elles doivent être acquittées (`0x30`) pour disparaître. La longueur est alors zéro ; aucune donnée n'accompagne le code d'erreur.

| Code | Signification |
|---|---|
| 4 | Erreur inconnue, ou redémarrage intempestif |
| 5 | Timeout de connexion |
| 6 | Timeout de déconnexion |
| 7 | Échec d'émission, par exemple si non connecté |
| 8 | Aucune trame UDP reçue depuis X secondes (par exemple 2 s) |
| … | Autres erreurs à définir |

**Réponse RSSI :** `0x80`. L'octet suivant contient le RSSI, LEN = 1, pas d'autre donnée. Pour obtenir le RSSI dynamiquement, l'application STM32 insère périodiquement des commandes `0x80`.

> ⚠ **Q2** : l'état et l'erreur partagent le même octet. Tant qu'une erreur n'est pas acquittée, l'état de connexion n'est plus visible, et aucune donnée UDP ne peut être transmise (LEN = 0). Même remarque pour la réponse RSSI, qui masque l'état pendant un échange.
> ⚠ **Q8** : la priorité entre erreur, réponse RSSI et trame UDP n'est pas définie lorsque plusieurs sont disponibles pour le même échange.
> ⚠ **Q3** : « connecté » désigne-t-il l'association Wi-Fi avec adresse IP, ou le dialogue applicatif avec la passerelle ?
> ⚠ **Q10** : l'erreur 8 avec X = 2 s est plus courte que la temporisation applicative (3 s) et proche de la période de la passerelle (1,5 s). Une seule trame UDP perdue la déclencherait.

---

## 8. Exigences

| N° | Exigence |
|---|---|
| E1 | La communication se fait par SPI, pour conserver tout le matériel existant. |
| E2 | Ce qui circule par SPI est constitué des deux tableaux : celui que la timonerie émet et celui qu'elle reçoit. |
| E3 | Le SPI est full duplex : quand le tableau sortant est émis, le tableau entrant est reçu simultanément. |
| E4 | Le firmware prend le tableau sortant et l'envoie en UDP. |
| E5 | Quand une trame UDP est reçue, elle est recopiée dans le tableau entrant, qui sera envoyé au STM32 lors du prochain échange SPI. |
| E6 | La cadence d'émission est celle des envois SPI : un tableau envoyé vers l'ESP32 déclenche l'émission UDP. |
| E7 | Si plusieurs trames UDP sont reçues entre deux émissions UDP, la dernière écrase les précédentes. |
| E8 | La transmission envoie 64 octets dans chaque sens simultanément. |
| E9 | Chaque tableau comporte deux octets supplémentaires au début (LEN, SPEC) et un octet CRC8 juste après la donnée utile ; le reste est complété par des zéros. Donnée utile ≤ 61 octets. Ordre : LEN, SPEC, donnée, CRC, zéros. |
| E10 | LEN = 0 : paquet vide, pour maintenir la cadence ; l'octet SPEC reste valide. Exception : LEN = 1 et SPEC = `0x80` côté ESP32 → STM32 : la donnée est le RSSI. |
| E11 | Les valeurs de SPEC sont celles du §7. |
| E12 | Gestion du CRC8 selon le §6 : CRC-8, polynôme 0x07, initialisation 0x00 ; trame au CRC faux ignorée ; trame vide si aucune trame valide n'est disponible. |
| E13 | En cas de plantage grave, la réinitialisation matérielle déjà implémentée dans l'Inkplate 6Motion reste disponible. |

> ⚠ **Q7** : E13 ne dit ni qui décide de la réinitialisation, ni sur quel critère (par exemple N échanges consécutifs sans trame valide).

> ⚠ **Q12** : exigences non fonctionnelles absentes : cadence nominale, latence maximale, délai maximal de détection de panne, watchdog, consommation, version du firmware, compteurs de diagnostic, procédure de téléchargement du firmware, critères de recette.

> ⚠ **Q13** : la librairie STM32 n'a pas d'exigences propres (API, compatibilité avec le noyau coopératif Aceroutine, DMA et cohérence du cache sur un STM32H7). Elle est annoncée dans le titre mais seulement décrite en creux au §5.

---

## 9. Règles de codage

*À préciser* (reprise de la version d'origine). Sujets à couvrir : langage et cadre de développement côté ESP32 (ESP-IDF ou Arduino-ESP32) et versions, style de nommage, langue des commentaires, gestion de la mémoire, traitement des erreurs.

---

## 10. Points ouverts

| Id | Sujet | Gravité |
|---|---|---|
| Q1 | Déclenchement des échanges SPI : événementiel (PA15) ou cadencé par le STM32 | Bloquant |
| Q2 | État et erreur partagent l'octet SPEC | Bloquant |
| Q3 | Sens de « connecté » (Wi-Fi ou applicatif) | Bloquant |
| Q4 | Contenu de la commande `0x03` (IP, ports) | Bloquant |
| Q5 | Interface SPI physique non définie | Bloquant |
| Q6 | Comportement au démarrage, persistance des paramètres, reconnexion | Important |
| Q7 | Détection d'un ESP32 muet, règle de réinitialisation matérielle | Important |
| Q8 | Priorité entre erreur, RSSI et trame UDP | Important |
| Q9 | Filtrage par l'ESP32 (source, longueur), flux de surveillance de 12 octets | Important |
| Q10 | Erreur 8 : seuil X et redondance avec la temporisation applicative | Important |
| Q11 | Encodage et limites : SSID, mot de passe, RSSI signé | Mineur |
| Q12 | Exigences non fonctionnelles absentes | Important |
| Q13 | Exigences de la librairie STM32 absentes | Important |
| Q14 | Cause racine du défaut SPI-AT non établie | Important |
| Q15 | Incohérences de forme et de référence | Mineur |

---

## Annexe : vecteurs de test du CRC8

CRC-8, polynôme 0x07, initialisation 0x00, sans inversion de bits, sans XOR final.

| Entrée (octets, hexadécimal) | CRC |
|---|---|
| ASCII `123456789` (valeur de contrôle classique) | `0xF4` |
| `00 00` (LEN = 0, SPEC = 0x00) | `0x00` |
| `00 80` (demande de RSSI) | `0x89` |
| `00 20` (ordre de connexion) | `0xE0` |
| `01 80 C4` (réponse RSSI de −60 dBm, `0xC4` en entier signé 8 bits) | `0x8F` |
| `16 10` suivi des octets `00` à `15` (LEN = 22, SPEC = 0x10, données `00 01 … 15`) | `0xB6` |
