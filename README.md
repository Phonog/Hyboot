# Hyboot
Logiciels pour les cartes du système de pilotage du bateau Hyboot
Le bateau Hyboot est un bateau habitable fluvial à propulsion hybride. La totalité des commandes de navigation est électrique. La propulsion comporte :
- un groupe électrogène Fischer Panda type AGT26 de 26 kW 48V
- une batterie LiFP de 48 V 628 Ah soit 30 kWh
- deux moteurs immergés Fischer Panda de 10 kW chaque
- un convertisseur-chargeur fournissant le 230 V 50 Hz pour usage domestique, et permettant la recharge de la batterie sur prise de quai.

Les moteurs immergés sont orientables et commandés par un vérin électrique.
La navigation est donc contrôlée par 4 paramètres : la vitesse de rotation (+ ou  -) de chaque moteur et l'orientation (+ ou -) de chaque moteur. Le pilotage s'effectue depuis un des 3 postes suivants:
- Le poste basique, filaire. Commande indépendante de chaque moteur, par levier + commande groupée des orientations par bouton pour la direction
- Le poste mobile filaire, petit boîtier portable muni d'un afficheur LCD 4x40, de boutons-poussoirs et de deux gros boutons, vitesse et direction. Différents modes de navigation sont offerts : normal, normal stabilisé par gyroscope, manoeuvre, propulseur d'étrave virtuel.
- Le poste mobile sans fil, en développement à cette date. Il est portable, comporte un afficheur graphique à encre électronique (e-paper ou e-ink) de 6 pouces, et communique par wifi avec le système.

Le système comporte plusieurs bus internes au système Fischer-Panda, plus un bus CAN pour la direction, le BMS, et divers accessoires (jauges, etc.). Une carte passerelle connecte ce bus CAN avec le système Fischer-Panda par liaison Ethernet. Le réseau Ethernet comprend aussi un modem-routeur muni d'une carte SIM pour permettre la télésurveillance.

  
