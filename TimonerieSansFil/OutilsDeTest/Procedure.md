# Procédure de test sur table

Le test sur table permet de tester :

- la carte passerelle ;
- la timonerie mobile filaire ;
- la timonerie mobile sans fil.

## Matériel nécessaire

- un PC (Windows) ;
- une carte passerelle ;
- la timonerie mobile filaire (optionnel) ;
- la timonerie sans fil (optionnel) ;
- un module CANable (USB vers CAN) ;
- un routeur-modem Teltonika : **RUT900 sur la table** de développement (le bateau réel est équipé d'un **RUT901**), ou équivalent ;
- toutes les interconnexions nécessaires.

Les outils de ce répertoire simulent les périphériques du bateau qui sont absents de la table.

## 1. Bus CAN : vérins et BMS

Simule : vérins gauche, vérins droit, BMS.

Le simulateur se connecte au bus CAN par l'interface CANable, branchée sur un port USB.

**Lancement :** double-cliquer sur `LancerSimulateurEnvironnementCAN.bat`. Il ouvre une fenêtre de commande, lance Python et le script `CANable5.py`. Si le script s'arrête, le lanceur le relance après 3 secondes.

Notes :

1. Pour afficher le trafic CAN avec CANgaroo, **démarrer CANgaroo en premier** : il est configuré pour utiliser le premier CANable branché, par ordre chronologique.
2. La DLL `libusb` est nécessaire pour que le script accède au pilote USB.
3. Les CANable n'ont pas de numéro de série USB : ils sont distingués par leur **position de branchement**. Ils doivent être connectés sur les **prises USB 2 et 3** du hub raccordé en USB-C.

**Variante :** utiliser un CANdapter commandé en port COM, avec le script `CANdapter5.py` (absent du dépôt). Moins rapide, avec des débordements (overrun) fréquents.

## 2. C3-Cockpit

1. Connecter la carte passerelle par un cordon RJ45 sur la prise Ethernet du PC, soit directement, soit en passant par le routeur-modem Teltonika.
2. Configurer l'adaptateur Ethernet du PC avec l'**adresse IP statique 192.168.17.50**, sans DHCP, sans DNS, sans passerelle.
3. Lancer le simulateur en double-cliquant sur `LancerSimulateurC3Cockpit.bat`. Il ouvre une fenêtre de commande, lance Python et le script `SimulateurC3Cockpit6.py`.

## 3. Timonerie sans fil seule

Elle peut être testée avec seulement un PC dont :

- le Wi-Fi est configuré avec l'adresse fixe **192.168.17.80**, ou
- le port Ethernet est configuré avec l'adresse fixe **192.168.17.80** et relié au routeur-modem par un câble.

Le simulateur émule alors la communication entre la timonerie et le reste du bateau, **uniquement** pour tester le trafic UDP et la connexion/déconnexion. Le comportement des autres parties du bateau n'est pas simulé.

**Lancement :** double-cliquer sur `LancerSimulateurHyboot.bat`. Il ouvre une fenêtre de commande et lance le script `SimulateurHyboot.py`.

## Aide

Aide sur l'exécution de scripts Python : <https://docs.python.org/3.13/tutorial/appendix.html#executable-python-scripts>
