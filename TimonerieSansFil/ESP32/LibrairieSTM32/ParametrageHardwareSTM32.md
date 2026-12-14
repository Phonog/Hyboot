# Parametrage Hardware

Ce fichier contient le parametrage du SPI et du signal RECU qui transmet l'état "trame UDP reçue" de l'ESP32 au STM32

# Paramétrage par défaut

Pour mémoire, sur la carte Inkplate 6Motion et dans l'environnement Arduino avec la librairie ESP32xxxx :

## Horloge système

* HSE_VALUE = 16.000 MHz
* SystemCoreClock = 480.000 MHz
* APB / Kernel SPI : 120.000 MHz

## SPI

* Diviseur = 8
* Fréquence = 15 MHz
* Mode 0 : CPOL=0, CPHA=0
* Ordre des bits : MSB en premier
* Taille du mot : 8 bits
* Mode Master.

## Signal hardware

PA15 : Input Pull-up
Le niveau bas est l'état logique false.

# Paramétrage pour le présent projet

## Horloge système

Ne pas modifier.

# SPI

La fréquence 15 MHz excède la fréquence max acceptable par le ESP32 en mode esclave. Le paramétrage sera :

Diviseur = 16
* Fréquence = 7.5 MHz
* Mode 0 : CPOL=0, CPHA=0
* Ordre des bits : MSB en premier
* Taille du mot : 8 bits
* Mode Master.

# Signal hardware

PA15 : Input Pull-up
Le niveau haut est l'état logique false.

