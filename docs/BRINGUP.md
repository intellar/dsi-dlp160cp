# Guide de Bring-Up & Dépannage — Raspberry Pi 5

Guide détaillé pour installer, vérifier et dépanner le **TI DLPDLCR160CPEVM** (`DLPC3421`) piloté par un **Raspberry Pi 5** en **MIPI DSI 4 lanes** via l'adaptateur **Intellar DSI-DLP160CP**.

---

## 1. Environnement cible vérifié

| Paramètre | Valeur testée |
| --- | --- |
| Matériel | Raspberry Pi 5 Model B Rev 1.0 (4 Go RAM) |
| OS / Noyau | Debian 12 (bookworm), `6.12.25+rpt-rpi-2712` (`aarch64`) |
| Dépendances | `raspberrypi-kernel-headers`, `device-tree-compiler`, `make`, `gcc`, `python3`, `python3-pip`, `i2c-tools` |
| Port DSI par défaut | `CAM/DISP 1` (`dsi1`, `/dev/i2c-11` alias `/dev/i2c-4`, contrôleur `1f00080000.i2c`) |

---

## 2. Vérifications matérielles avant mise sous tension

1. **Continuité du câble FPC 22 broches (`J1`, `0.5 mm`) :**
   - Vérifier **Pin 1 ↔ Pin 1** sur un câble nu avant le premier allumage (`Pin 1 = GND`, `Pin 22 = +3.3 V`, sérigraphié sur `F.SilkS`).
   - Utiliser un câble **Type A** (contacts du même côté / *same-side*, non inversé) sur **`CAM/DISP 1`** (ou ajouter `,dsi0` à `dtoverlay=dlp160cp-dsi` pour `CAM/DISP 0`).
2. **Câble I2C (`J3` → EVM `J8`, connecteurs `S4B-ZR` 4 broches JST ZH `1.5 mm`) :**
   > **ERRATUM MATÉRIEL (Rev 2.0-top) :**
   > Le symbole schématique `J8` de `DLP094A` ne suit pas l'ordre physique des broches sur le PCB `DLP094B` (confirmé par la netlist Gerber `IPC356A.ipc` et au multimètre). De haut (côté `TP18`) en bas (côté `U10`) :
   > - `J8-1` = `DEV_P3P3V` (`0 V`, `R59` DNI)
   > - `J8-2` = **`DGND` (`GND`)**
   > - `J8-3` = **`DEV_SCL` (`3.3 V`)**
   > - `J8-4` = **`DEV_SDA` (`3.3 V`)**
   >
   > Sur `DSI-DLP160CP Rev 2.0-top`, `J3` est câblé `1:NC, 2:SCL, 3:SDA, 4:GND`. Un câble droit 1-pour-1 **ne fonctionne donc pas sur la Rev 2.0-top** (il relie `J3-2 SCL` à `J8-2 GND`). Réorganiser les 4 fils côté `J8` (sans soudure, en soulevant les languettes du boîtier JST ZH) :

     | `J3` (`DSI-DLP160CP Rev 2.0-top`) | Signal | `J8` (`EVM DLP094B`, haut `TP18` → bas `U10`) |
     | --- | --- | --- |
     | **`J3-1`** | `NC` | **`J8-1`** (`DEV_P3P3V` DNI, haut côté `TP18`) |
     | **`J3-4`** | **`GND`** | **`J8-2`** (`DGND`, 2ᵉ broche) |
     | **`J3-2`** | **`SCL`** | **`J8-3`** (`DEV_SCL`, 3ᵉ broche) |
     | **`J3-3`** | **`SDA`** | **`J8-4`** (`DEV_SDA`, bas côté `U10`) |

   - Vérifier que le cavalier **`SH-J6` (`I2C_EN`)** sur l'EVM est bien en place sur les broches **`1–2`** (côté pastille carrée, active le buffer `U11` `TXS0102`).
3. **Alimentation de l'EVM :**
   - Alimenter l'EVM par son port **USB-C (`5 V / 1 A`)**, puis basculer **`SW1` sur ON**.
   - Vérifier que la LED **`D4` (`3V3`)** de la carte adaptatrice `DSI-DLP160CP` est allumée.
4. **Éviter la contention I2C du menu de boot `MSPM0G3507` :**
   - *Sans carte SD :* attendre ~6 s après avoir mis `SW1` sur ON avant de lancer `dlp160-dsi init-dsi`.
   - *Recommandé (boot DSI instantané) :* placer une carte micro-SD FAT32 dans `J1` de l'EVM avec un fichier `conf.txt` contenant :
     ```text
     boot_up_mode 3
     ```

---

## 3. Installation et mise à jour

### 3.1 Installation initiale

Sauvegarder `config.txt` puis lancer `install.sh` :

```bash
sudo cp -n /boot/firmware/config.txt /boot/firmware/config.txt.bak-dlp160cp
cd dsi-dlp160cp
chmod +x install.sh
sudo ./install.sh
sudo reboot
```

Actions réalisées par `install.sh` :
1. **`[1/4]` Driver DRM noyau :** compile et installe `panel-ti-dlpc3421.ko` puis lance `depmod -a`.
2. **`[2/4]` Device Tree Overlay :** compile `dlp160cp-dsi.dtbo` dans `/boot/firmware/overlays/` et ajoute `dtoverlay=dlp160cp-dsi` dans `/boot/firmware/config.txt`.
3. **`[3/4]` SDK & CLI Python :** installe `dlp160-dsi` et `smbus2` via `pip3 install --break-system-packages`.
4. **`[4/4]` Service `systemd` :** installe et active `/etc/systemd/system/dlp160-dsi.service`.

### 3.2 Mise à jour du SDK Python ou du service (sans recompiler le driver)

```bash
cd dsi-dlp160cp
sudo rm -rf *.egg-info build
sudo pip3 install --break-system-packages --no-deps --no-build-isolation .
sudo cp systemd/dlp160-dsi.service /etc/systemd/system/ && sudo systemctl daemon-reload
sudo systemctl restart dlp160-dsi.service
```

> [!WARNING]
> Supprimer `*.egg-info` et `build` avant de relancer `pip3 install` s'ils ont été créés par `root`.

---

## 4. Vérification post-redémarrage

### 4.1 Pile vidéo MIPI DSI / DRM

```bash
dmesg | grep -E "rp1dsi|dlpc3421"
```

Sortie attendue :

```text
drm-rp1-dsi 1f00130000.dsi: rp1dsi_host_attach: Attach DSI device name=dlpc3421-dsi channel=0 lanes=4 format=0 flags=0xe3 hs_rate=0 lp_rate=0
drm-rp1-dsi 1f00130000.dsi: [drm] rp1dsi: Nominal Byte clock 23750000 DPI clock 31666634 (parent rate 200000000)
drm-rp1-dsi 1f00130000.dsi: [drm] fb0: drm-rp1-dsidrmf frame buffer device
drm-rp1-dsi 1f00130000.dsi: rp1dsi_bind succeeded
panel-ti-dlpc3421 1f00130000.dsi.0: TI DLPC3421 4-lane MIPI DSI panel registered (640x360 nHD)
```

> **Note horloge HS :** `Byte clock = 23 750 000 B/s` correspond à `190 Mbps/lane`, soit **`HS_CLK = 95 MHz`** (dans la plage relaxée `95–235 MHz` où `tHS-PREPARE + tHS-ZERO >= 465 ns`).

Connecteur DRM exposé :
- `/sys/class/drm/card0-DSI-2/status` → `connected`
- `/sys/class/drm/card0-DSI-2/enabled` → `enabled`
- `/sys/class/drm/card0-DSI-2/modes` → `640x360` (60 Hz & 120 Hz)
- Bus I2C `CAM/DISP 1` : `/dev/i2c-11` (lien symbolique `/dev/i2c-4 -> i2c-11`)

### 4.2 Bus de contrôle I2C (`0x1B`)

```bash
sudo pinctrl get 40,41              # Doit afficher hi / hi
sudo /usr/sbin/i2cdetect -y -r 11   # Doit afficher "1b"
dlp160-dsi --bus 11 status          # Vérifier device_id: 0x0E, short_status: 0x81
```

### 4.3 Critère de verrouillage DSI fiable

Après `init-dsi` (ou au boot via `dlp160-dsi.service`) :
- `short_status` = **`0x81`** (aucune erreur de communication)
- `ext_video_fmt` (`08h`) = **`0x24`** (`RGB888` auto-détecté)
- `auto_framing.vtotal` = **`533`** (correspond au mode DRM)

> Les valeurs `hactive`/`vactive` reflètent la config `2Eh` et ne prouvent pas à elles seules le verrouillage du flux.

---

## 5. Détails techniques importants

### 5.1 Pause du flux DSI pendant `init-dsi` (LP11)

Le `DLPC3421` exige que les lignes DSI soient en **LP11** (aucun flux HS actif) pendant sa configuration (`D7h`, `10h`, `2Eh`, `BDh`, `07h`, `05h`). Envoyer `init-dsi` pendant que le Pi diffuse en HS empêche le verrouillage du récepteur (la dernière image ou un checkerboard reste figé, `ext_video_fmt = 0x21`, `vtotal = 376`).

`dlp160-dsi init-dsi` gère cela automatiquement (désactivable avec `--no-pause`) :

```bash
echo 4 | sudo tee /sys/class/graphics/fb0/blank   # CRTC off -> LP11
dlp160-dsi --bus 11 init-dsi --no-pause
echo 0 | sudo tee /sys/class/graphics/fb0/blank   # Redémarrage LP11 -> HS
```

> [!NOTE]
> Le blanking via `fb0` fonctionne lorsqu'aucun compositeur (labwc / wayfire / X) n'est maître DRM sur `card0`. Avec un compositeur actif, coupez et relancez la sortie DSI via ce compositeur (ex. `wlr-randr --output DSI-2 --off` / `--on`).

### 5.2 Orientation de l'image (`14h`)

`Write Display Image Orientation (14h)` écrit l'état absolu (pas un basculement) :
- `dlp160-dsi flip` (`0x00`) : aucun flip (image native en miroir gauche/droite)
- `dlp160-dsi flip --h` (`0x04`) : flip axe long
- `dlp160-dsi flip --v` (`0x02`) : flip axe court (**retenu** en `ExecStartPost` dans `systemd/dlp160-dsi.service`)
- `dlp160-dsi flip --h --v` (`0x06`) : rotation 180°

### 5.3 Points connus / à surveiller

- **Blanking horizontal en LP :** `rp1-dsi` force actuellement `LP_HFP_EN` (et `LP_HBP_EN` sauf en mode `SYNC_PULSE`). Fonctionnel sur banc, à garder en tête pour les tests en température.
- **Mires internes (`0x0B`) :** le `DLPC3421` attend un nombre d'octets spécifique par motif ; le `checkerboard` attend **6 octets** (déjà géré dans `dlp160_dsi/dlpc3421.py`).

---

## 6. Dépannage rapide

| Symptôme | Cause probable | Solution |
| --- | --- | --- |
| `SDA`/`SCL` tirés à `lo` (`pinctrl get 40,41`) | Câble `J3 ↔ J8` inversé ou court-circuit | Vérifier l'ordre des fils côté `J8` (`J3-1, J3-4, J3-2, J3-3`) |
| `i2cdetect` vide (`0x08–0x77`) | Cavalier `SH-J6` (`I2C_EN`) sur `2–3` | Basculer `SH-J6` sur **`1–2`** |
| Checkerboard ou dernière image figé après `init-dsi` | Flux HS actif pendant la config | Relancer `dlp160-dsi init-dsi` (sans `--no-pause`) ou blanker `fb0` |
| `short_status = 0x83` | Erreur de commande I2C ou contention `MSPM0G3507` | Attendre 6 s après `SW1 ON` (ou utiliser `conf.txt` avec `boot_up_mode 3`) |
| `auto_framing` à `0` | Problème de lien DSI ou timing D-PHY | Vérifier `dmesg \| grep rp1-dsi` et la continuité de la nappe FPC |

---

## 7. Commandes de test utiles

```bash
# État complet
dlp160-dsi --bus 11 status

# Initialisation DSI 640x360 @ 60 Hz + orientation
dlp160-dsi --bus 11 init-dsi --width 640 --height 360 --hs-clk 96
dlp160-dsi --bus 11 flip --v

# Redémarrage et contrôle du service systemd
sudo systemctl restart dlp160-dsi.service
systemctl status dlp160-dsi.service --no-pager

# Tests visuels et lumière structurée
dlp160-dsi --bus 11 pattern checkerboard
dlp160-dsi --bus 11 init-dsi --hs-clk 96
dlp160-dsi --bus 11 mono g
dlp160-dsi --bus 11 mono rgb
dlp160-dsi --bus 11 leds 200 250 250
dlp160-dsi --bus 11 bypass on
```

---

## 8. Rollback (désactivation rapide)

```bash
sudo systemctl disable --now dlp160-dsi.service
sudo cp /boot/firmware/config.txt.bak-dlp160cp /boot/firmware/config.txt
sudo reboot
```
