# Outils de test sur table

Scripts Python qui émulent sur un PC les éléments du bateau absents de la table, pour tester la carte passerelle, la timonerie filaire et la timonerie sans fil. Mode d'emploi complet : `Procedure.txt`.

**Tous ces outils sont pour Windows** (modules `msvcrt`, `netsh`, PowerShell, fichiers `.bat`). Ils ne s'exécutent pas sous Linux. On peut seulement vérifier leur syntaxe (`python -m py_compile`).

## Les outils

| Lanceur | Script | Rôle |
|---|---|---|
| `LancerSimulateurEnvironnementCAN.bat` | `CANable5.py` | Simule sur le bus CAN (125 kb/s) les vérins gauche et droit et le BMS, via un adaptateur USB-CAN CANable |
| `LancerSimulateurC3Cockpit.bat` | `SimulateurC3Cockpit6.py` | Simule le C3-Cockpit côté Ethernet (192.168.17.50, port 80) pour une carte passerelle physique |
| `LancerSimulateurHyboot.bat` | `SimulateurHyboot.py` | Joue le rôle de la **passerelle** vis-à-vis de la timonerie sans fil : trames UDP |

## Simulateur Hyboot (UDP)

- Le PC prend l'adresse **192.168.17.80** (masque /24) ; le script la configure sous Windows.
- Écoute les commandes de **22 octets** sur le port 8001 ; répond par des trames d'**état de 44 octets** vers le port 9002 de la timonerie.
- Hors connexion : trame de repos vers 192.168.17.255:9002 toutes les 1,5 s. Déconnexion après 3 s sans commande.
- Émet aussi un flux de « surveillance » de 16 octets vers 192.168.17.255:9003 toutes les 0,5 s (non décrit dans le cahier des charges ESP32 car non pertinent ici, mais coexiste dans l'espace de transmission).
- Ne simule que le trafic UDP et la connexion/déconnexion, pas le comportement des autres parties du bateau.

## Pièges connus

- Les `.bat` demandent les droits administrateur : ils forcent le profil réseau Ethernet en **Privé**, car Windows le remet en Public et bloque la communication.
- CANable : l'adressage se fait par **position sur le bus USB** (prises 2 et 3 du hub USB-C), car ces adaptateurs n'ont pas de numéro de série. Il faut la DLL `libusb`. Pour CANgaroo, le lancer en premier.
- `Procedure.txt` cite `LancerSimulateurEnvironnement.bat` et `CANdapter5.py`, qui n'existent pas sous ces noms.

## Règles

- Ne pas renommer un script sans mettre à jour le `.bat` qui le lance et `Procedure.txt`.
- Si le protocole UDP change, mettre à jour `SimulateurHyboot.py` en même temps que la spécification (`../ESP32/`).
