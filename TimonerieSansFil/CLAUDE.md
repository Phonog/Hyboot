# Timonerie sans fil

Sous-projet : poste de pilotage mobile **sans fil** du bateau Hyboot. Contexte général du bateau : `../CLAUDE.md`.

## Matériel

Console basée sur un **Inkplate 6Motion** (Soldered) :

- afficheur e-paper 6 pouces ;
- un **STM32H743ZIT6** qui exécute l'application ;
- un coprocesseur **ESP32-C3** pour le Wi-Fi ;
- périphériques intégrés : codeur angulaire, accéléromètre, gyroscope, capteur température/humidité, LED trichrome, carte SD, 3 boutons latéraux ;
- alimentation USB-C et batterie LiPo (3000 mAh d'origine ; une batterie de plus grande capacité est câblée en parallèle).

Interface homme-machine ajoutée dans le coffret : 2 potentiomètres (direction, vitesse), 4 boutons-poussoirs de menu, 1 bouton de trompe, un buzzer. La mesure de tension de batterie sert à estimer le niveau de charge (pas de jauge dans la librairie Soldered).

## Fonctionnement

- Modes de navigation : repos, normal, gyroscope (avec trim), **propulseur d'étrave** (nouveau par rapport à la console filaire), manœuvre, menu.
- La timonerie est un **terminal** : elle ne transmet que des états. La machine d'état est dans la carte passerelle.
- Communication avec la passerelle par **UDP en Wi-Fi** : trame d'état de 44 octets reçue, trame de commande de 22 octets émise. Cahier des charges du firmware : `ESP32/FirmwareESP32/SpecFirmware.md`. Contenu des trames : `ESP32/StructureDonnees.md`.

## Logiciel de l'application console

- Dialecte C++ de l'**Arduino IDE 2**.
- Noyau multitâche **Aceroutine** : coopératif, sans pile, très rapide mais très limité. Il impose l'architecture du code : jamais d'attente bloquante.
- Tâches dans `loop()` : IHM, UDP, Batterie, Pouls. Tâches d'interruption : voyants, buzzer, calcul PID.
- La mise à jour de l'afficheur dure environ 1 s : des `Yield()` y sont insérés (environ toutes les 50 ms).
- Accents dans les polices : glyphes de remplacement (`{` accent aigu, `|` circonflexe, `}` grave) à placer avant la lettre. Voir `../Docs/ArchitectureConsoleMobileHyboot.docx`.
- **Les sources de cette application ne sont pas encore dans le dépôt.**

## Dossiers

| Dossier | Contenu |
|---|---|
| `Conception/` | Documents de conception de la console (pour l'instant vide : le document Word d'architecture est dans `../Docs/`) |
| `ESP32/` | Liaison SPI ↔ Wi-Fi : `FirmwareESP32/` (firmware ESP32-C3), `LibrairieSTM32/` (librairie côté STM32), `StructureDonnees.md` (trames). Voir son `CLAUDE.md` |
																				
																								   
| `OutilsDeTest/` | Simulateurs Python (PC Windows) pour tester sur table : voir son `CLAUDE.md` |

## Règles

- Ne pas modifier `../Docs/*.docx` (maintenus dans Word).
- Toute évolution du protocole UDP ou SPI se fait **d'abord dans la spécification**, ensuite dans le code.
- Compatible avec le noyau coopératif : pas de `delay()` long, pas d'attente active dans l'application.
- Pas d'allocation dynamique de mémoire.
