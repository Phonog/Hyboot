# Liaison SPI ↔ Wi-Fi (ESP32-C3 et librairie STM32)

## Pourquoi ce dossier existe

Le firmware **SPI-AT** d'Espressif rendait la communication STM32 ↔ ESP32 non fiable (blocages fatals). Il est remplacé par :

1. un **firmware ESP32-C3** dédié (`FirmwareESP32/`) ;
2. une **librairie C++ côté STM32** (`LibrairieSTM32/`), qui interface l'application avec l'ESP32. Attention : elle s'exécute sur le **STM32**, pas sur l'ESP32.

**Source de vérité :**

- `FirmwareESP32/SpecFirmware.md` : cahier des charges du firmware (ce fichier n'en est qu'un résumé) ;
- `StructureDonnees.md` : contenu des trames de 22 et 44 octets (hors périmètre, pour la compréhension) ;
- `ParametrageSPI.md` : paramétrage du SPI (parties STM32 et ESP32, comparaison en cours) et du signal « donnée disponible ». La spécification de la librairie STM32 est à écrire.

## Résumé du protocole

**Côté Wi-Fi (UDP)**

- Trame d'état : 44 octets, passerelle → timonerie. Trame de commande : 22 octets, timonerie → passerelle.
- Passerelle : 192.168.17.80, port 8001. Diffusion hors connexion : 192.168.17.255. Écoute de la timonerie : port 9002.
- Ce sont des **états** : une trame perdue n'a qu'un impact temporel.
- L'ESP32 recopie les trames **brutes**, sans les interpréter. La machine d'état du dialogue est dans l'application STM32.

**Côté SPI (full duplex, 64 octets dans chaque sens)**

```
[LEN][SPEC][donnée 0..61 octets][CRC8][zéros jusqu'à 64]
```

- CRC-8, polynôme 0x07, initialisation 0x00, sur LEN + SPEC + données. Trame au CRC faux ignorée.
- Pas de donnée : LEN = 0 (paquet vide, pour la cadence). Les données peuvent être une trame reçue par UDP, ou le retour de la valeur du RSSI, ou (à définir ultérieurement) des données internes à fin de diagnostic en cas d'erreur.
- Signal « donnée disponible » : IO3 de l'ESP32 vers PA15 du STM32 (actif bas, entrée avec pull-up).
- Si plusieurs trames UDP arrivent avant une lecture SPI, la plus récente écrase les autres (double tampon, sections critiques).
- SPEC, STM32 → ESP32 : `0x00` vide, `0x01` SSID, `0x02` mot de passe, `0x03` IP destination, `0x04` port local, `0x05` port distant, `0x06` timeout de réception, `0x10` trame UDP à émettre, `0x20` connexion, `0x21` déconnexion, `0x30` acquittement d'erreur, `0x80` demande de RSSI, `0xA5` réinitialisation.
- SPEC, ESP32 → STM32 : **état** dans le quartet bas (0 déconnecté, 1 connexion en cours, 2 connecté, 3 déconnexion en cours) + **erreur** dans le quartet haut (persistante jusqu'à acquittement). `0x80` = réponse RSSI (LEN = 1, octet signé en dBm).
- Détail et cas particuliers : §7 de la spécification.

## État du travail

- La spécification est **en cours de rédaction** : points ouverts listés au §10 (marque ⚠ Qn).
- `FirmwareESP32/` et `LibrairieSTM32/` ne contiennent pas encore de sources.
- Environnement : Arduino IDE 2 (exigence E15). Règles de codage : **non décidées** (§9 de la spécification).

## Règles pour Claude

- Ne pas trancher seul un point ouvert : le rappeler et poser la question.
- Ne jamais coder en dur SSID ni mot de passe Wi-Fi. Prévoir un fichier de secrets ignoré par Git (`secrets.h`) et un exemple versionné (`secrets.example.h`).
- Tout changement de constante de protocole (tailles, ports, valeurs de SPEC, CRC) s'accompagne de la mise à jour de la spécification.
- Pas d'allocation dynamique nulle part, et notamment dans le chemin critique (réception UDP, échange SPI).
- Côté STM32 : API non bloquante, compatible avec le noyau coopératif Aceroutine ; attention à la cohérence du cache pour les tampons DMA (STM32 de la famille H7). Piège : les COROUTINEs ne préservent pas les variables locales non STATIC à travers les COROUTINE_YIELD() et COROUTINE_DELAY().
- Les tests sur table se font avec `../OutilsDeTest/SimulateurHyboot.py`, qui joue le rôle de la passerelle (PC en 192.168.17.80). L'échange SPI lui-même ne peut être testé qu'avec le matériel.
