# Intellar DSI-DLP160CP — Raspberry Pi 5

Logiciels, documentation Raspberry Pi et boîtier imprimable en 3D pour piloter le module **Texas Instruments DLPDLCR160CPEVM** (`DLP160CP` `640×360` nHD DMD + `DLPC3421` MIPI DSI natif + `DLPA2005`) depuis un **Raspberry Pi 5** en **MIPI DSI 4 lanes**.

- **100 % des 40 GPIOs** du Raspberry Pi 5 restent libres.
- **Driver DRM noyau** (`panel-ti-dlpc3421`), **Device Tree overlay** (`dlp160cp-dsi.dtbo`), **service `systemd`** et **SDK/CLI Python** (`dlp160-dsi`).
- **Boîtier 3D 2 pièces** pour Raspberry Pi 5 + support EVM inclus dans [`enclosure/`](enclosure/README.md).

## Photos de la carte (`Rev 2.0-top`)

| Face supérieure (`F.Cu`) | Face inférieure (`B.Cu`) |
| :---: | :---: |
| ![Face supérieure du PCB Intellar DSI-DLP160CP](media/dsi-dlp160cp-pcb-top.jpg) | ![Face inférieure du PCB Intellar DSI-DLP160CP](media/dsi-dlp160cp-pcb-bottom.jpg) |
| *Connecteur FPC 22 broches, ESD, I2C vers `J8`, port Qwiic, LED `3V3` et pastilles `IO0/IO1/GND`* | *Connecteur Hirose 36 broches `J2` uniquement (`4-Lane MIPI DSI`)* |

| Montée sur `J10` (`DLPDLCR160CPEVM`) | Connexion Raspberry Pi 5 (1 seule nappe FPC) |
| :---: | :---: |
| ![DSI-DLP160CP montée sur J10 de l'EVM](media/dsi-dlp160cp-j10-mounted.jpg) | ![Banc de test Raspberry Pi 5 + DSI-DLP160CP + EVM](media/dsi-dlp160cp-bench-setup.jpg) |
| *Adaptateur enfiché sur `J10`, câble I2C vers `J8` et port Qwiic libre* | *Pi 5 relié par une seule nappe FPC 22 broches — les 40 GPIOs restent libres* |

## Installation rapide (Raspberry Pi OS 64-bit)

### Option 1 : package `.deb` (recommandé)

Téléchargez le dernier `.deb` dans [Releases](https://github.com/intellar/dsi-dlp160cp/releases), puis :

```bash
sudo apt install ./dsi-dlp160cp_*.deb
sudo reboot
```

Le package contient l’overlay **`dlp160cp-dsi.dtbo` précompilé**, la CLI Python **`dlp160-dsi`**, le service **`systemd`** et le driver noyau géré par **DKMS** (recompilé automatiquement à chaque mise à jour du noyau Raspberry Pi OS).

Pour désinstaller proprement :

```bash
sudo apt remove dsi-dlp160cp
```

### Option 2 : depuis les sources

```bash
sudo apt update && sudo apt install -y raspberrypi-kernel-headers device-tree-compiler python3-pip i2c-tools
git clone https://github.com/intellar/dsi-dlp160cp.git dsi-dlp160cp
cd dsi-dlp160cp
chmod +x install.sh
sudo ./install.sh
sudo reboot
```

L'installeur effectue :
1. Compilation et installation du module noyau `panel-ti-dlpc3421.ko`
2. Compilation et installation de l'overlay `/boot/firmware/overlays/dlp160cp-dsi.dtbo` et ajout de `dtoverlay=dlp160cp-dsi` dans `/boot/firmware/config.txt`
3. Installation du SDK et de la CLI Python `dlp160-dsi`
4. Installation et activation du service `systemd` `dlp160-dsi.service`

Pour utiliser **CAM/DISP 0** au lieu de **CAM/DISP 1**, remplacez la ligne dans `/boot/firmware/config.txt` par :

```ini
dtoverlay=dlp160cp-dsi,dsi0
```

## Branchements matériels

1. **Nappe MIPI DSI (`J1`, FPC 22 broches `0.5 mm`) :**
   - Utiliser un câble **Type A** (contacts du même côté / *same-side*, non inversé) et vérifier la continuité **Pin 1 ↔ Pin 1** (`Pin 1 = GND`, `Pin 22 = +3.3 V`) avant la première mise sous tension.
   - Connecter sur **`CAM/DISP 1`** (ou **`CAM/DISP 0`** avec `,dsi0`).
2. **Câble I2C (`J3` → EVM `J8`, JST ZH 4 broches `1.5 mm`) :**
   - **Attention (Rev 2.0-top) :** le symbole schématique TI `J8` ne suit pas l'ordre physique du PCB `DLP094B`. Sur la carte `DSI-DLP160CP Rev 2.0-top`, les fils côté `J8` doivent être ordonnés ainsi :

     | `J3` (`DSI-DLP160CP Rev 2.0-top`) | Signal | `J8` (`EVM DLP094B`, haut `TP18` → bas `U10`) |
     | --- | --- | --- |
     | `J3-1` | `NC` | `J8-1` (`DEV_P3P3V`, DNI) |
     | `J3-4` | `GND` | `J8-2` (`DGND`) |
     | `J3-2` | `SCL` | `J8-3` (`DEV_SCL`) |
     | `J3-3` | `SDA` | `J8-4` (`DEV_SDA`) |

   - Vérifier que le cavalier **`SH-J6` (`I2C_EN`)** sur l'EVM est bien positionné sur les broches **`1–2`**.
3. **Alimentation :**
   - Alimenter le `DLPDLCR160CPEVM` via son port **USB-C (`5 V / 1 A`)** puis basculer **`SW1` sur ON**.

## Astuce : éviter la contention I2C au boot (`conf.txt`)

Au démarrage, le microcontrôleur `MSPM0G3507` de l'EVM exécute une séquence de boot d'environ 5 s sur `I2C0`.
- **Sans carte SD :** le service `systemd` attend `6 s` avant d'exécuter `dlp160-dsi init-dsi`.
- **Boot DSI instantané (recommandé) :** placez une carte micro-SD FAT32 dans `J1` de l'EVM avec un fichier `conf.txt` d'une ligne :
  ```text
  boot_up_mode 3
  ```

## Utilisation de la CLI

```bash
dlp160-dsi status                      # État I2C, horloge HS DSI et auto-framing (BAh)
dlp160-dsi init-dsi --hs-clk 96        # Bascule en 640x360 @ 60 Hz (pause du flux DSI incluse)
dlp160-dsi init-dsi --hs-clk 120       # Bascule en 640x360 @ 120 Hz
dlp160-dsi flip --v                    # Orientation verticale (retenue sur banc)
dlp160-dsi mono g                      # Mode monochrome vert pur (lumière structurée)
dlp160-dsi mono rgb                    # Retour en mode RGB
dlp160-dsi leds 200 250 250            # Courants LED RGB manuels (DAC)
dlp160-dsi bypass on                   # Désactive LABB/CAIC/CCA (réponse linéaire)
dlp160-dsi pattern checkerboard        # Mire de calibration interne
```

## Documentation & boîtier 3D

- **Guide de bring-up & dépannage Raspberry Pi 5 :** [`docs/BRINGUP.md`](docs/BRINGUP.md)
- **Boîtier 3D Raspberry Pi 5 + plateau EVM (`STL`, `3MF`, `STEP`, `FCStd`, script FreeCAD) :** [`enclosure/README.md`](enclosure/README.md)

## Structure du dépôt

```text
dsi-dlp160cp/
├── README.md                  # Présentation & démarrage rapide
├── install.sh                 # Script d'installation Raspberry Pi 5
├── pyproject.toml             # Packaging Python (dlp160-dsi)
├── dlp160_dsi/                # SDK & CLI Python (contrôle I2C du DLPC3421)
├── driver/                    # Module noyau DRM MIPI DSI (panel-ti-dlpc3421)
├── dtoverlay/                 # Device Tree overlay (dlp160cp-dsi.dts)
├── systemd/                   # Service de boot automatique (dlp160-dsi.service)
├── docs/
│   └── BRINGUP.md             # Guide détaillé de bring-up & dépannage
└── enclosure/                 # Boîtier imprimable en 3D RPi 5 + EVM
```
