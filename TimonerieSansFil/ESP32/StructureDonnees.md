# Structure des données échangées entre la carte principale et le module ESP32

Le périmètre des projets FirmwareESP32 et LibrairieSTM32 s'arrête à la transmission d'un tableau de 22 octets nommé Commande vers le ESP32 et d'un tableau de 44 octets nommé Etat vers le STM32
Cette info est hors périmètre et ne sert que pour la compréhension.

Voici les définitions en C de ces structures.

```c
// Mot de commande envoyé par Timonerie sans fil vers PasserelleTimonerie
  typedef struct sCommande {
    int16_t DirBabord ;         // 0
    int16_t DirTribord ;        // 2
    int16_t JoystickBabord ;    // 4
    int16_t JoystickTribord ;   // 6
    uint8_t Groupe ;            // 8 devra être transtypé de teCommandeGroupe
    uint8_t Trompe ;            // 9 booleen
    uint8_t BoutonVirtuel ;     // 10 devra être transtypé de teBoutonVirtuel
    uint8_t RAZGyro ;           // 11
    uint8_t MemoriserTrimBabord ; // 12         le trim était écrit directement depuis la timonerie CAN
    int8_t TrimBabord ;         // 13           cette fonction a été ajoutée dans la passerelle 
    uint8_t MemoriserTrimTribord ;  // 14
    int8_t TrimTribord ;        // 15
    int16_t PotDirection ;      // 16
    int16_t PotVitesse ;        // 18
    uint8_t DemandeControle ;   // 20 devra être transtypé de teDemandeControle
    uint8_t Sequence ;              // 21 pour avoir un nombre pair d'octets
  } tsCommande ;

typedef union uCommande {
  uint8_t Tampon[sizeof(tsCommande)] ;
  tsCommande Commande ;
} tuCommande ;

// Mot d'état envoyé de PasserelleTimonerie à timonerie sans fil
typedef   struct sEtat {
    int16_t DirBabord ;           // 0
    int8_t TrimBabord ;           // 2
    uint8_t EtatBabord ;          // 3
    int16_t DirTribord ;          // 4
    int8_t TrimTribord ;          // 6
    uint8_t EtatTribord ;         // 7
    int16_t VitesseGyrBrute ;     // 8
    int16_t VitesseGyrCalibree ;  // 10
    uint8_t VitesseAuFond ;       // 12
    uint8_t EtatGPS ;             // 13
    uint8_t EtatGyro ;            // 14 bit 0 = gyroscope valide ; bit 1 = RAZ effectuée
    uint8_t PuissanceBabord ;     // 15
    uint16_t RegimeBabord ;       // 16
    uint16_t RegimeTribord ;      // 18
    uint8_t PuissanceTribord ;    // 20
    uint8_t EtatGroupe ;          // 21 Transtypé de teEtatGroupe
    uint16_t PuissanceGroupe ;    // 22
    uint8_t EtatHDSRemote ;       // 24 Transtypé de teEtatHDSRemote
    uint8_t ModeConnexion ;       // 25
    uint16_t NumeroErreurHDS ;    // 26
    uint16_t SOCx10 ;             // 28
    int16_t CourantBatterie ;     // 30
    int16_t CourantMaxiBatterie ; // 32
    int16_t TensionBatterie ;     // 34
    uint16_t TensionCelluleBasse ;  // 36
    int16_t TemperatureBatterie ; // 38
    uint8_t TypeEcranErreur ;     // 40
    int8_t DisjoncteurFerme ;      // 41
    int8_t BarreTimoneriePrincipale ; // 42
    int8_t ErreurCANBMS ;         // 43
  } tsEtat ;

typedef union uEtat {
  uint8_t Tampon[sizeof (tsEtat)] ;
  tsEtat  Etat ;                  
} tuEtat ;
```

Contrôle recommandé à la compilation, pour garantir les tailles échangées :

```c
static_assert(sizeof(tsCommande) == 22, "tsCommande doit faire 22 octets");
static_assert(sizeof(tsEtat) == 44, "tsEtat doit faire 44 octets");
```
