# Cahier des charges : firmware ESP32-C3

Projet Hyboot, sous-projet Timonerie sans fil

| | |
|---|---|
| Objet | Liaison SPI ↔ UDP entre le STM32 et l'ESP32-C3 de la carte Inkplate 6Motion |
| Remplace | Le firmware SPI-AT fourni par Espressif |
| Statut | **Version reformatée, en cours de révision.** Issue du document `SpecFirmwareSpecial.txt`, obsolète |
| Source de vérité | Ce fichier, une fois validé |

**Lecture des marques :**

- `Exx` reprennent la numérotation des exigences de la version d'origine (§5, points 1/ à 13/).
- **⚠ Qn** signale un point ambigu, incohérent ou manquant à trancher. La liste est au §11. Cette notation est historique, ce qui explique les carences dans les numéros.

---

## 1. Objectif

Le sous-projet Timonerie sans fil utilise un module d'affichage e-ink **Inkplate 6Motion** (société Soldered). Il comporte :

- un **STM32H743ZIT6** qui commande l'affichage et offre les entrées-sorties vers le monde extérieur ;
- un module **ESP32-C3** qui gère la communication Wi-Fi.

Pendant le développement, la communication STM32 ↔ ESP32 s'est révélée peu fiable : elle bloque souvent de façon fatale, ce qui est incompatible avec une télécommande de bateau. Une longue analyse n'a pas permis de corriger le défaut. Cela a fait suspecter la spécification SPI-AT d'Espressif elle-même.

**Décision :** abandonner SPI-AT (protocole universel) et le remplacer par un firmware ESP32 dédié à Hyboot, accompagné d'une librairie de communication spécifique côté STM32.
Dans le dépôt Git, le firmware et la librairie ont chacun leur répertoire distinct dans le répertoire ESP32.

Note : la spec de la librairie est à écrire.

---

## 2. Environnement d'utilisation

- La timonerie sans fil communique avec le reste du bateau par **trames UDP en Wi-Fi**.
- Le bateau comporte un **routeur-modem Teltonika RUT901** qui relie le réseau Ethernet interne et le Wi-Fi. Pour le test sur table, le banc de test est équipé d'un RUT900, fonctionnellement équivalent.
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

### 3.2 Déroulement

1. **Hors connexion**, la passerelle émet une trame d'état de 44 octets toutes les 1,5 s vers 192.168.17.255, depuis son port 8001.
2. La timonerie, au démarrage, écoute ce sous-réseau sur le port 9002. À réception d'une trame **valide**, elle émet sa trame de commande de 22 octets vers 192.168.17.80, port 8001.
3. La passerelle reçoit la commande, l'interprète, **passe à l'état connecté** et répond par une trame d'état vers l'adresse IP de la timonerie, qu'elle connaît désormais, port 9002.
4. La timonerie reçoit la trame d'état et y répond ; le dialogue continue indéfiniment.
5. Côté timonerie : si rien n'est reçu pendant **1 s**, elle réémet sa trame de commande, puis chaque seconde jusqu'à réception d'une trame d'état. Après **3 s** sans réponse, elle se déconnecte et passe en erreur.
6. Côté passerelle : sans commande reçue pendant **1,5 s**, elle répète la trame d'état vers la timonerie. Si **3 s** après la dernière trame reçue elle n'a toujours rien reçu, elle repasse en mode déconnecté et émet à nouveau vers l'adresse de diffusion toutes les 1,5 s.
7. Le routeur modem auquel la timonerie sans fil est connecté émet en permanence, toutes les 0.5 s, une trame UDP de 16 octets produite par la passerelle vers l'adresse de diffusion, port 9003. Comme l'ESP32 filtre les trames notamment par le port de destination, le firmware ne reçoit pas ce trafic et la timonerie n'en est pas affectée sauf pour des considérations d'encombrement temporel.

---

## 4. Répartition des responsabilités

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
- Le signal **Enable** du SPI est mis à l'état actif.
- La librairie de communication **transfère par SPI** le tableau d'octets de commande et **reçoit par SPI** le tableau d'octets d'état.
- Le signal **Enable** du SPI est mis à l'état inactif.
- Des mécanismes de protection adéquats sont nécessaires : la transmission UDP n'est pas synchrone avec la génération et l'utilisation des données par l'application.
- Le transfert SPI se fait par une boucle de programme.
- **PA15** est configurée en entrée logique avec pull-up. Elle reçoit le signal `RECU`  indiquant une donnée disponible ou une erreur détectée dans l'ESP32.

### 5.2 Côté ESP32

- Chaque trame UDP reçue est **recopiée brute** dans le tampon de trame SPI. Ce tampon est complété par la longueur et l'octet SPEC, et le CRC est calculé puis placé juste après la fin de la donnée.
- L'ESP32 initialise le DMA pour gérer la transmission en mode esclave, et charge le tampon du SPI avec le premier octet à émettre. La séquence sera déclenchée sur détection du **Enable** (sélection de l'esclave SPI) actif.
- L'ESP32 met alors à `true` le **signal de donnée disponible `RECU`**, recopié sur la sortie **IO3** (`true` = niveau bas).
- Le STM32 détecte le signal RECU et actionne la boucle de transmission SPI
- L'ESP32 détecte le cycle de transmission par le signal **Enable**. Ceci déclenche la séquence DMA qui transfère un par un les octets du buffer (8 bits) du SPI vers le tableau de données reçues et du tableau des données envoyées vers le buffer du SPI.
- La séquence DMA s'arrête quand **Enable** devient inactif.
- A ce moment, l'ESP32 remet le signal `RECU` à `false` le plus vite possible, pour éviter l'émission par le maître d'une trame de données inutile ; PA15 repasse à haut.
- À ce moment aussi, le tampon SPI contient la trame de commande. L'ESP32 la dépouille immédiatement, l'émet en UDP vers l'adresse de la passerelle.
- Si une nouvelle trame SPI contenant le tableau Commande est reçue alors que le wifi n'est pas disponible (transmission précédente non terminée par exemple), il sera transmis en UDP dès que possible, mais en laissant un délai minimal de 100 ms avec le début de l'émission précédente.
- Si une trame Commande est reçue alors que l'ESP32 est incapable de l'envoyer (par exemple s'il est déconnecté), il lève la condition d'erreur 0x40.
- Si **plusieurs trames UDP** arrivent avant qu'une séquence de lecture SPI ait eu lieu, **la plus récente écrase les plus anciennes**. Un **double tampon commutable** et des **sections critiques** sont nécessaires à cet endroit.

### 5.3 Séquence d'un échange

1. L'ESP32 reçoit une trame UDP, prépare le tampon SPI et met à true le signal `RECU`, ce qui abaisse IO3.
2. Si une trame UDP n'est pas reçue, mais qu'une condition d'erreur est présente (par exemple déconnexion), le signal RECU est également mis à true.
3. Le STM32 voit PA15 à bas, met à jour le tampon de commande et lance le transfert SPI (DMA).
4. L'échange est full duplex : la commande part vers l'ESP32 pendant que l'état arrive.
5. À la fin du transfert, le STM32 interprète l'octet SPEC et en l'absence d'erreur, copie la trame d'état reçue dans l'union de 44 octets.
6. L'ESP32 émet la commande en UDP, puis met `RECU` à false, ce qui relève IO3.

Ce mode de fonctionnement est celui de la routine normale. Les cas particuliers sont 
1. L'émission des paramètres vers le ESP32 à l'initialisation.
2. La requête pérodique du RSSI.

Dans ces cas, l'émission d'une trame SPI par le STM32 n'est pas en réponse à la transition de PA15 (signal `RECU`), mais de sa propre initiative.
La requête de RSSI met à true le signal RECU pour que l'application récupère la réponse.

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

**Paquet émis vide :** si LEN = 0, le paquet est vide. Cela permet de maintenir une cadence fixe si nécessaire, qu'il y ait ou non des données à transmettre. L'octet SPEC reste valide. Exemple : relecture du mot d'état/erreur ou requête pour avoir le RSSI ou le numéro de version.

**Paquet reçu vide :** dans le cas où le maître envoie une commande qui doit retourner normalement le tableau Etat, si une nouvelle trame UDP n'est pas arrivée depuis la lecture précédente, le tampon d'émission SPI du firmware est vide et la trame SPI retournée est vide. Ceci peut arriver notamment après une séquence de traitement d'un état d'erreur ou de relecture du RSSI ou du numéro de version, quand le maître détecte un signal `RECU` vrai car il l'a relu avant que l'ESP32 ait eu le temps de le remettre à `false`. Cette situation doit être considérée normale.

### CRC8 (E12)

- Algorithme **CRC-8, polynôme 0x07, valeur initiale 0xFF**.
- La vérification commence par vérifier que LEN <= 61. Une valeur supérieure peut être due à une erreur de transmission.
- Calculé sur tous les octets qui le précèdent : LEN, SPEC, données utiles.
- Toute trame reçue avec LEN > 61 ou dont le CRC est faux, est **ignorée**, des deux côtés. Du côté maître, la cause probable est que l'ESP32 est inactif ou planté. Cette situation peut être traitée par le STM32 en faisant une réinitialisation hardware du ESP32.
- Si un ordre de transmission arrive alors qu'aucune trame valide n'est disponible, l'ESP32 émet une **trame vide** (LEN = 0) en respectant la structure, sans donnée.

Vecteurs de test (voir l'annexe).

---

## 7. Octet SPEC

### 7.1 Du STM32 vers l'ESP32

Note : une exigence est de réduire le temps de transmission du tableau de commande pour réduire le temps de réaction au changement des commandes manuelles. Dans ce but, partout où c'est possible, les trames SPI comportent le tableau de commande avec LEN = 22.

| SPEC | Signification | Donnée associée |
|---|---|---|
| `0x00` | Paquet vide, cadencement | |
| `0x01` | Paramètre SSID | Chaine ASCII de longueur max 32, longueur spécifiée dans LEN |
| `0x02` | Paramètre mot de passe | Chaine ASCII de longueur max 61, longueur spécifiée dans LEN |
| `0x03` | Paramètre IP destination des trames émises | 4 octets non signés, LSB en premier, LEN = 4 (par défaut : 192.168.17.80) |
| `0x04` | Paramètre Port local | nombre 16 bits non signé LSB en premier, LEN = 2 (par défaut : 9002) |
| `0x05` | Paramètre Port distant | nombre 16 bits non signé LSB en premier, LEN = 2 (par défaut : 8001) |
| `0x06` | Durée timeout de connexion en ms | nombre 16 bits non signé LSB en premier, LEN = 2 (par défaut : 5000) |
| `0x07` | Durée timeout de réception en ms | nombre 16 bits non signé LSB en premier, LEN = 2 (par défaut : 5000) |
| `0x10` | Trame de données UDP à émettre | tableau Commande, LEN = 22 |
| `0x20` | Ordre de connexion | LEN = 0 |
| `0x21` | Ordre de déconnexion | LEN = 0 |
| `0x30` | Acquittement de la dernière erreur : cette erreur disparaît du paquet retourné par l'ESP32 | LEN = 0 |
| `0x80` | Demande de lecture du RSSI | tableau Commande, LEN = 22 |
| `0x90` | Demande de lecture numéro de version | LEN = 0 |
| `0xA5` | Ordre de réinitialisation | LEN = 0 |

D'autres commandes pourront être ajoutées si le besoin apparaît.

### 7.2 De l'ESP32 vers le STM32

Tout paquet de longueur non nulle contient des données reçues par UDP, sauf si SPEC = `0x80` (LEN = 1, la donnée est le RSSI, octet signé, gamme -100..0).

Cet octet contient simultanément l'état et la première erreur détectée. Pour cela, l'état est placé dans le quartet inférieur, et l'erreur dans le quartet supérieur.
L'octet SPEC est la somme des valeurs ci-après :

**États :**
Mutuellement exclusifs
| Code | Signification |
|---|---|
| 0 | Non initialisé |
| 1 | Non connecté |
| 2 | Connexion en cours |
| 3 | Connecté |
| 4 | Déconnexion en cours |

**Erreurs.** Elles sont **persistantes** : elles doivent être acquittées (`0x30`) pour disparaître. 
Si une erreur a déclenché dans le firmware la compilation d'une structure de diagnostic, elle est retournée comme donnée au lieu de la trame UDP normale. La longueur est alors celle de la structure.
Les erreurs sont mutuellement exclusives, et sont prioritaires sur la réponse à la commande 0x80 (requête du RSSI).

| Code | Signification |
|---|---|
| 0x10 | Erreur inconnue, ou redémarrage intempestif |
| 0x20 | Timeout de connexion |
| 0x30 | Timeout de déconnexion |
| 0x40 | Échec d'émission, par exemple si non connecté |
| 0x50 | Aucune trame UDP reçue depuis X secondes ; X défini par le paramètre 0x07 |
| … | Autres erreurs à définir |

Note : "connexion" signifie ici connecté en wifi au point d'accès. La connexion logique avec la passerelle est traitée au niveau applicatif ; l'état correspondant est contenu dans la trame d'état.

Note : une erreur est prioritaire sur une trame UDP reçue. Une erreur survenue ET une trame UDP reçue pouvant être simultanées (à l'intérieur de la granularité temporelle du logiciel), si l'application (STM32) reçoit une des trames SPI qui ne contiennent pas de trame UDP (erreur, lecture RSSI), elle devra acquitter d'abord l'erreur ou le retour de la valeur du RSSI.

La séquence complète de réception et d'acquittement d'une erreur, déclenchée par le signal RECU, est :
- L'ESP32 signale par le signal RECU à true qu'un évènement est à prendre en compte.
- L'application envoie une trame de données, contenant le tableau Commande, avec SPEC = 0x10 et LEN = 22.
- Comme une erreur est présente, l'ESP32 ignore la donnée reçue (le tableau Commande).
- L'ESP32 retourne une trame dont l'octet SPEC contient l'erreur, et la donnée est la structure d'erreur visant à diagnostiquer le problème ; LEN = longueur de ladite structure.
- L'application voit l'erreur présente et envoie une trame d'acquittement (octet SPEC = 0x30), sans donnée.
- L'ESP32 retourne la trame dont l'octet SPEC contient l'erreur une seconde fois.
- L'ESP32 traite l'acquittement et remet le signal RECU à false, sauf si une trame UDP est arrivée dans l'intervalle.
- Si l'ESP32 a déjà remis RECU à false, et qu'une trame UDP est arrivée avant que le maître ait envoyé la trame suivante, le signal RECU est remis à true.
- L'application voit l'erreur présente dans la trame reçue et envoie à nouveau une trame d'acquittement (octet SPEC = 0x30), sans donnée.
- L'ESP32 retourne une trame sans erreur (sauf si une nouvelle erreur est survenue depuis), et avec une donnée reçue si disponible.
- Suite du fonctionnement normal, l'application attend un signal RECU à true. Si une nouvelle erreur a été détectée, la séquence reprend au début.

**Chronogramme de cette séquence :**

<img width="1568" height="1384" alt="erreur" src="https://github.com/user-attachments/assets/49bc8679-a1f6-46ee-b295-fafe94956f2d" />


**Retour de données accessoires :** 

* Pour le RSSI : `0x80 + état`. L'octet suivant contient le RSSI sur un octet signé, valeur en dBm, LEN = 1, pas d'autre donnée. Pour obtenir le RSSI dynamiquement, l'application STM32 insère périodiquement des commandes `0x80`. Le code 0x80 n'est pas persistant.
* Pour le numéro de version : `0x90 + état`. La donnée contient le numéro de version sous la forme d'un nombre calculé ainsi : 
100 x Version majeure + Version mineure. Cette requête n'a besoin d'être envoyée qu'une fois lors de l'initialisation, d'où l'absence de trame Commande dans la trame SPI qui contient l'ordre 0x90.

| Code | Signification |
|---|---|
| 0x80 | Retour de la valeur lue du RSSI, LEN = 1 |
| 0x90 | Retour de la valeur lue du numéro de version, LEN = 2 |

La séquence complète de chacune de ces requêtes, déclenchée sur l'initiative de l'application, est :
- L'application envoie une trame avec l'octet SPEC = le code de requête, et la donnée spécifiée en 7.1.
- L'ESP32 retourne une trame de données si disponible, sinon une trame vide.
- L'ESP32 prépare la réponse à la requête et met le signal RECU à true.
- L'application attend le signal RECU. Quand il arrive, elle envoie une trame de donnée avec l'octet SPEC = 0x10, et le tableau Commande avec LEN = 22.
- L'ESP32 retourne une trame avec une donnée et l'octet SPEC conformes au tableau ci-dessus, puis remet le signal RECU à false.
- L'application récupère la donnée.
- Suite du fonctionnement normal.

**Chronogramme de cette séquence :**

<img width="1568" height="1200" alt="requete" src="https://github.com/user-attachments/assets/74ee5d5a-00ce-4226-8751-9b2e8a3dc109" />


---

## 8. Configuration hardware et software, comportement en session

### 8.1 SPI

* Mode : esclave
* Taille du mot : 8 bits
* Ordre des bits : MSB en premier
* Horloge : mode 0 (CPOL = 0, CPHA = 0)

Note : la fréquence de transmission est fixée par le CLK du maître (le STM32). Le hardware du ESP32 limite la fréquence à 10 MHz. La spécification de la librairie qui s'exécute sur le STM32 en tient compte.

### 8.2 Signal RECU

Sort sur IO3, niveau bas = true, état après reset : haute impédance, puis push-pull niveau haut.

### 8.3 Filtrage des trames UDP entrantes

* Le wifi se connecte sur le point d'accès en invoquant le DHCP
* Le wifi doit être configuré en mode UDP.
* Il ne doit accepter de trames entrantes que sur son adresse IP propre ou l'adresse .255, ET sur le port 9002

### 8.4 Démarrage
Dans ce paragraphe "connecté" signifie connecté au SSID après vérification du mot de passe, et non connecté logiquement, ce qui est du niveau applicatif.

* Au démarrage, l'état est 0x00 : non initialisé. L'ESP32 initialise son code et ses périphériques.
* Puis il scanne l'environnement pour connaître la liste des points d'accès. Ce scan prend une durée à définir ultérieurement.
* Le scan terminé, il passe son état à 0x01 : non connecté, et attend un ordre de connexion sur l'un d'eux.
* Si il reçoit un ordre de connexion sur un SSID appartenant à la liste, il passe à l'état 0x02 : connexion en cours, et se connecte. En cas d'échec il réitère jusqu'à 2 fois avant de retourner à l'état 0x01 : non connecté + 0x20 : timeout connexion. L'échec signifie non-connexion au bout du temps spécifié par le paramètre 0x06.
* Si il reçoit un ordre de connexion et que le SSID demandé est absent de la liste, il retourne un état 0x01 : non connecté immédiatement.
* une fois connecté, il passe son état à 0x03 : connecté, mais n'engage aucun échange avec l'hôte de sa propre initiative.

### 8.5 En cours de session

* Si une déconnexion a lieu (par exemple si la timonerie est hors de portée du point d'accès), une tentative de reconnexion unique est permise si elle peut être faite en moins de 1.5 s. Il repasse à l'état 0x02 : connexion en cours.
* Si impossible de reconnecter en 1.5 s, ou si reconnexion possible en 1.5 s mais que la tentative de reconnexion a échoué, il passe à l'état 0x01 : non connecté + 0x20 : timeout connexion, et aucune émission de trame ne sera tentée.
* La cessation du trafic est détecté selon le timeout spécifié par la commande 0x06. Ceci est reporté à l'applicatif par l'erreur 0x50.

### 8.6 En fin de session

* Si le maître demande la déconnexion, la procédure est conduite jusqu'à déconnexion, et l'état passe à 0x01 : non connecté, sans erreur. Si cette procédure excédait pour une raison extérieure la durée spécifiée en dur dans le code (à définir), l'erreur 0x30 : durée de déconnexion excessive serait levée, et l'état resterait à 0x03 : connecté.

Note : cette spécification a été définie afin d'envisager tous les cas. Il est probable que l'erreur de non-déconnexion ne puisse pas arriver.

### 8.7 Réinitialisation sur commande
Il y a deux moyens de réinitialiser le module ESP32 : par coupure et rétablissement de l'alimentation par le STM32, ou par commande logicielle.

* Commande logicielle : la commande 0xA5, envoyée par le maître sur une trame à son initiative, produit le redémarrage du firwmare ESP32 sans coupure de courant, ce qui est plus rapide. Lorsque le maître a envoyé la trame 0xA5, il reste en attente en envoyant périodiquement des trames vides. Il doit voir d'abord passer des trames incorrectes, tant que l'ESP32 n'a pas démarré, l'état de l'ESP32 qui passe à 0x00 : non initialisé, puis 0x01 : non connecté. L'ESP32 est alors prêt à commencer une session.

### 8.8 Persistance des paramètres

* Aucun paramètre ne sera mémorisé pour la session ultérieure

### 8.9 Diagnostics

* En cas d'erreur, un courte structure de données (à définir) sera retournée avec la trame portant l'indication d'erreur

## 9. Exigences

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
| E10 | LEN = 0 : paquet vide, pour envoyer des commandes ou en réception si aucune trame UDP n'a été reçue ; l'octet SPEC reste valide. Exception : LEN = 1 et SPEC = `0x80` côté ESP32 → STM32 : la donnée est le RSSI. |
| E11 | Les valeurs de SPEC sont celles du §7. |
| E12 | Gestion du CRC8 selon le §6 : CRC-8, polynôme 0x07, initialisation 0xFF ; trame avec LEN > 61 ou au CRC faux ignorée ; trame vide si aucune trame valide n'est disponible. |
| E13 | En cas de plantage grave, la réinitialisation matérielle déjà implémentée dans l'Inkplate 6Motion reste disponible. La prise en compte de cette situation est faite au niveau applicatif et ne concerne pas le firmware |
| E14 | La cadence de transmission UDP doit être supérieure ou égale à 4 aller-retours par seconde, en supposant un temps de traitement nul dans l'applicatif. |
| E15 | Le développement doit être fait dans l'environnement Arduino IDE2. Le téléchargement est fait par la liaison série, avec interface de type ESP32 Auto Downloader, modèle HW-979 |
| E16 | La version initiale du firmware est 1. Les évolutions successives incrémentent ce nombre de 1 unité à chaque fois. |
| E17 | L'ESP32 sera protégé par un watchdog déclenchant après 5 secondes de fonctionnement anormal (le timeout de réception est un fonctionnement normal). |

La librairie STM32 fait l'objet d'un document séparé.

---

## 10. Règles de codage

* Le codage se fera en dialecte Arduino (Mélange de C et de C++).
* Environnement de développement : Arduino IDE2 + pilote SPI esclave ESP-IDF.
* Commentaires en français.
* Versions : une version majeure et une version mineure stockées dans une constante, par exemple 215 = majeure 2, mineure 15.
* Nommage des identifiants (variables et fonctions) : exemples : SignalRecu, CompteurIterations, LectureReponse(), etc.
* Nommage des macros et constantes : exemples : DUREE_TIMEROUT, PORT_LOCAL
* Pas d'allocation dynamique de mémoire
* Utilisation de structures de données au lieu de variables indépendantes quand c'est pertinent.
* Pour les constantes de petite taille, préférer les macros ; pour celles de grande taille, préférer les structures initialisées et stockées en mémoire de programme.
* Utilisation de compilation conditionnelle pour réserver la place des développements dont la spécification est en attente pour faciliter l'ajout ultérieur.

---

## 11. Points ouverts

| Id | Sujet | Gravité |
|---|---|---|
| Q12 | Exigences non fonctionnelles absentes | Important |
| Q14 | Cause racine du défaut SPI-AT non établie | Important |
| Q15 | Incohérences de forme et de référence | Mineur |

---

## Annexe : vecteurs de test du CRC8

CRC-8, polynôme 0x07, initialisation 0xFF, sans inversion de bits, sans XOR final.

| Entrée (octets, hexadécimal) | CRC |
|---|---|
| ASCII `123456789` (valeur de contrôle classique) | `0xFB` |
| `00 00` (LEN = 0, SPEC = 0x00) | `0xD7` |
| `00 80` (demande de RSSI) | `0x5E` |
| `00 20` (ordre de connexion) | `0x37` |
| `01 80 C4` (réponse RSSI de −60 dBm, `0xC4` en entier signé 8 bits) | `0xA4` |
| `16 10` suivi des octets `00` à `15` (LEN = 22, SPEC = 0x10, données `00 01 … 15`) | `0x07` |
