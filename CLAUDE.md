# Hyboot : logiciels du système de pilotage

Sommet de la hiérarchie du projet. Ce fichier donne le contexte général ; chaque sous-dossier a son propre `CLAUDE.md` avec les détails.

## Le bateau en bref

Bateau habitable fluvial à propulsion hybride, toutes commandes de navigation électriques.

- Groupe électrogène Fischer Panda AGT26, 26 kW, 48 V
- Batterie au lithium fer phosphate (LiFP) 48 V, 628 Ah (environ 30 kWh)
- Deux moteurs immergés Fischer Panda de 10 kW, orientables par vérin électrique
- Convertisseur-chargeur 230 V (usage domestique et recharge sur quai)

La navigation se règle par 4 paramètres : vitesse (+ ou −) et orientation (+ ou −) de chaque moteur.

## Postes de pilotage

1. **Poste basique, filaire** : un levier par moteur, un bouton pour la direction.
2. **Poste mobile filaire** : boîtier portable, afficheur LCD 4x40, boutons-poussoirs, deux gros boutons (vitesse, direction). Modes : normal, normal stabilisé par gyroscope, manœuvre, propulseur d'étrave virtuel.
3. **Poste mobile sans fil** : **en développement**. Afficheur e-paper 6 pouces, liaison Wi-Fi.

## Réseaux

- Bus CAN à 125 kb/s : direction, BMS, accessoires (jauges, etc.).
- Une **carte passerelle** (Olimexino STM32) relie le CAN et l'Ethernet vers le C3-Cockpit (système Fischer Panda).
- Le réseau Ethernet contient aussi un routeur-modem Teltonika avec carte SIM (télésurveillance par SMS). Sous-réseau 192.168.17.0/24.

## Structure du dépôt

```
README.md                      Présentation publique
CLAUDE.md                      Ce fichier
Docs/                          Les documents Word
        Docs/ArchitectureTechnique.docx    Description complète de l'équipement technique
        Docs/Manuel de Pilotage.docx        Utilisation des postes de pilotage
        Docs/ArchitectureConsoleMobileHyboot.docx Conception de la console sans fil (en cours)
TimonerieSansFil/              Sous-projet en cours (voir son CLAUDE.md)
```

Les sources des cartes déjà en service (passerelle, timonerie mobile filaire, vérins, jauges, etc.) sont décrites dans `ArchitectureTechnique.docx` mais **ne sont pas dans ce dépôt**. Elles sont sur le poste de l'auteur.

## Travail en cours

Sous-projet **Timonerie sans fil**, en particulier le firmware ESP32-C3 : `TimonerieSansFil/ESP32/`.

## Règles de travail

- Langue : **français** pour la documentation, les commentaires et les messages de commit.
- Les `.docx` sont **maintenus à la main dans Word** par l'auteur. Ne pas les modifier : signaler dans la réponse ce qu'il faudrait y changer.
- Lire un `.docx` : `pandoc "fichier.docx" -t plain --wrap=none` si pandoc est disponible ; sinon demander un export.
- Le dépôt est **public** : ne jamais y mettre de mot de passe, SSID Wi-Fi, clé ou numéro de téléphone.
- Ne pas deviner un paramètre matériel ou réseau absent des documents : poser la question.
- Quand un document et le code se contredisent, le signaler plutôt que trancher en silence.

