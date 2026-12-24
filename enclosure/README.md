# Boîtier Raspberry Pi 5 + support EVM DLPDLCR160CPEVM

Boîtier 2 pièces imprimable en 3D pour **Raspberry Pi 5** (85 × 56 mm) avec, au-dessus
du Pi, un **plateau à rebords** qui retient le **TI `DLPDLCR160CPEVM`** (base plastique
68.5 × 58.5 mm) centré au-dessus du Pi.

La CAO de référence est `rpi5_dlp160cp_enclosure.FCStd` (FreeCAD 26.3). Le fichier ne
contient **que les 2 solides finaux** (`Boitier_RPi5`, `Plateau_EVM`) : la géométrie est
« figée » (pas d'historique de construction). La construction paramétrique complète est
dans `build_enclosure.py` (toutes les cotes en tête de script) ; les cotes ci-dessous
sont celles du modèle.

## Fichiers

| Fichier | Contenu |
| --- | --- |
| `rpi5_dlp160cp_enclosure.FCStd` | Projet FreeCAD **propre** : 2 objets seulement (`Boitier_RPi5`, `Plateau_EVM`) |
| `build_enclosure.py` | Script de reconstruction complète (cotes paramétriques) — `freecadcmd build_enclosure.py` régénère FCStd + STEP + STL + 3MF |
| `rpi5_dlp160cp_enclosure.step` | Export STEP des 2 pièces (assemblées, positions nominales) |
| `rpi5_dlp160cp_enclosure.3mf` | Les 2 pièces pour trancheuse 3MF (2 objets, 3 940 triangles) |
| `rpi5_dlp160cp_boitier.stl` | **Pièce 1 à imprimer** — boîtier RPi 5 (fond + parois + entretoises + pions de vis) |
| `rpi5_dlp160cp_plateau_evm.stl` | **Pièce 2 à imprimer** — plateau / couvercle porte-EVM (poche 69.5 × 59.5, rebord 5 mm) |
| `rpi5_dlp160cp_enclosure_preview.png` | Vue iso de l'assemblage (rendu STL) |
| `rpi5_dlp160cp_enclosure_bottom.png` | Vue de dessous (grilles de ventilation) |

### Ce qu'il faut envoyer à l'imprimante

* **Uniquement** `rpi5_dlp160cp_boitier.stl` et `rpi5_dlp160cp_plateau_evm.stl`
  (ou `rpi5_dlp160cp_enclosure.3mf` qui contient exactement ces 2 pièces).
* Le `.step` et le `.FCStd` ne servent qu'à la CAO / au contrôle, pas au tranchage.
* Dans le trancheur : « poser sur le plateau » (les pièces sont modélisées en position
  assemblée : le plateau est à Z = 24..32 mm, le boîtier à Z = 0..24 mm), échelle 100 %,
  **aucun support**. Vérifier l'encombrement affiché : Pièce 1 = 92.5 × 71.0 × 24 mm
  (pions de vis compris), Pièce 2 = 92.5 × 73.0 × 8 mm.
* Si un export doit être refait à la main depuis FreeCAD : ne sélectionner que les 2
  objets visibles `Boitier_RPi5` et `Plateau_EVM` puis *Fichier ▸ Exporter ▸ STL/3MF*.
  (Dans l'ancienne version du `.FCStd` à 55 objets, ces 2 pièces étaient `A_Boitier` et
  `B_Plateau` ; tout le reste — `A_Body`, `A_Std*`, `A_Pad*`, `Cut_*`, `Tools_T*`,
  `B_Plate`, `B_Ear*`, `B_Rim`, `C_*` — n'était qu'outillage de construction.)

## Système de coordonnées

Origine `(0, 0, 0)` = coin **bas-gauche du PCB du Raspberry Pi**, `Z = 0` = face
inférieure du boîtier (posé sur la table).

* `X` : 0 → 85 mm (bord gauche = fente micro-SD → bord droit = RJ45 + USB-A)
* `Y` : 0 → 56 mm (bord avant = USB-C + 2× micro-HDMI → bord arrière = GPIO 40 broches)
* `Z` : 0 → 32 mm (hauteur totale hors EVM)

## Pièce 1 — `Boitier_RPi5` (92.5 × 63.5 × 24 mm, ~27.7 cm³)

| Élément | Cote |
| --- | --- |
| Encombrement extérieur | 92.5 × 63.5 mm (X −3.75..88.75, Y −3.75..59.75) |
| Épaisseur de paroi | 3.45 mm |
| Épaisseur du fond | 2.0 mm |
| Cavité intérieure | 85.6 × 56.6 mm (jeu **0.3 mm** sur le PCB 85 × 56) |
| Entretoises Pi | 4 × Ø6 mm, H = 3.0 mm (PCB sur Z = 5.0..6.6), perçage Ø2.4 (vis M2.5 autotaraudeuse) aux trous RPi 58 × 49 mm : `(3.5, 3.5)`, `(61.5, 3.5)`, `(3.5, 52.5)`, `(61.5, 52.5)` |
| Pions de vis du plateau | 4 × Ø6 mm sur les parois avant/arrière, Z = 13.5..24, perçage Ø2.7 (M3) à `(2.2, −4.5)`, `(82.8, −4.5)`, `(2.2, 60.5)`, `(82.8, 60.5)` |
| Ventilation | 6 fentes 31 × 2.5 mm dans le fond (Z = 0..2) |

### Ouvertures (issues du dessin mécanique officiel Raspberry Pi 5)

| Connecteur | Position (mm) | Ouverture (mm) |
| --- | --- | --- |
| USB-C (alim) | centre X = 11.2, paroi Y = 0 | X 4.2..18.2, Z 3.5..13.0 (14.0 × 9.5 mm, élargi pour le surmoulage plastique) |
| micro-HDMI 1 | centre X = 25.8, paroi Y = 0 | X 20.5..31.1, Z 4.5..12.5 (10.6 × 8.0 mm) |
| micro-HDMI 2 | centre X = 39.2, paroi Y = 0 | X 33.9..44.5, Z 4.5..12.5 (10.6 × 8.0 mm) |
| RJ45 + USB-A empilé inférieur | Y 0..21.3 et centre Y = 29.1, paroi X = 85 | Y −0.3..36.8, Z 6.0..24.0 |
| USB-A empilé supérieur | centre Y = 47.0, paroi X = 85 | Y 39.3..54.7, Z 6.0..24.0 |
| micro-SD (encoche en U, bord gauche) | carte sur Y 22.2..33.7, paroi X = 0 | Y 21.0..36.0, Z 2.6..24.0 (ouverte vers le haut pour insérer le Pi 5 carte installée) |
| Nappe GPIO 40 broches | paroi Y = 56 | X 8.0..57.0, Z 12.0..17.0 |

Connecteurs internes du Pi 5 (repérés sur le dessin officiel + photo du product brief) :

| Connecteur Pi 5 | Position | Accès avec le plateau |
| --- | --- | --- |
| DSI 22 broches (FPC, dessus) | X ≈ 47.2..50.5, Y 0..16.2 | ✅ par l'ouverture centrale 60 × 50 (la nappe sort vers le haut) |
| CSI 22 broches (FPC, dessus) | X ≈ 53.4..56.5, Y 0..16.2 | ✅ idem |
| Header PoE 2 × 2 (dessus) | X ≈ 58..62, Y ≈ 5..9 | ✅ dans l'ouverture centrale |
| PCIe 16 broches (FPC, dessus) | bord gauche X 1.3..4.4, Y 24.6..35.4 | ❌ sous le plateau (non utilisé par le kit) |

Dégagements verticaux sous le plateau (dessous du plateau à Z = 24.0) :

| Élément Pi 5 | Haut (Z) | Jeu |
| --- | --- | --- |
| Connecteurs USB-A empilés (16 mm au-dessus du PCB) | 22.6 | **1.4 mm** |
| RJ45 (13.5 mm) | 20.1 | 3.9 mm |
| Header GPIO (8.5 mm) | 15.1 | 8.9 mm |
| USB-C / micro-HDMI (~3.4 mm) | 10.0 | 14.0 mm |

## Pièce 2 — `Plateau_EVM` (92.5 × 73 × 8 mm, ~11.4 cm³)

| Élément | Cote |
| --- | --- |
| Plaque | 3.0 mm d'épaisseur (Z 24.0..27.0), même empreinte que le boîtier |
| Poche de l'EVM | **69.5 × 59.5 mm** (base 68.5 × 58.5 + **0.5 mm de jeu par côté**), profondeur 5.0 mm, centrée sur le Pi (X 7.75..77.25, Y −1.75..57.75) |
| Rebords | épaisseur 2.0 mm, hauteur **5.0 mm** au-dessus du fond de poche (sommet Z = 32.0) → ne masque pas l'optique |
| Plateau « ajouré » | ouverture centrale **60 × 50 mm** (X 12.5..72.5, Y 3.0..53.0) → surface d'appui de l'EVM = bande de **4.75 mm** sur chaque bord, passage libre pour la nappe DSI/FFC et l'air |
| Fixation | 4 oreilles Ø8 mm avec perçage Ø3.4 + fraisure Ø6.2 × 2 mm, alignées sur les pions du boîtier |

Remarque : le rebord est affleurant aux parois du boîtier sur les grands côtés
(Y = −3.75 et Y = 59.75), et rapporté à 2 mm du bord de plaque sur les petits côtés.
La surface supérieure de la plaque (Z = 27.0) reste disponible entre le rebord et le
bord extérieur pour coller une étiquette ou visser des accessoires.

## Assemblage

1. Imprimer les 2 pièces (voir ci-dessous).
2. Visser le Raspberry Pi 5 sur les 4 entretoises du boîtier : 4 × vis **M2.5 × 6 mm**
   (insérées par le dessus dans les perçages Ø2.4 des entretoises).
3. Poser le plateau `Plateau_EVM` sur le boîtier et le fixer : 4 × vis **M3 × 10 mm**
   (fraisures Ø6.2 dans les oreilles, taraudage direct dans les perçages Ø2.7 des pions).
4. Poser l'EVM dans la poche (base plastique 68.5 × 58.5) — jeu 0.5 mm par côté.
   La carte DSI-DLP160CP se monte ensuite au-dessus de l'EVM sur ses entretoises M2
   (5.0 mm) et la nappe 22 pins redescend vers le connecteur DSI du Pi par l'ouverture
   centrale de 60 × 50 mm.

## Impression 3D (FDM)

| Paramètre | Pièce 1 `Boitier_RPi5` | Pièce 2 `Plateau_EVM` |
| --- | --- | --- |
| Orientation | fond (Z = 0) sur le plateau | dessous de la plaque (Z = 24) sur le plateau, rebords vers le haut |
| Supports | aucun (linteaux des ouvertures = ponts courts ; la fente GPIO de 49 mm est le seul pont long, éventuellement à brider) | aucun |
| Matériau conseillé | PETG / PLA, 3.45 mm de paroi → 3–4 périmètres à 0.4 mm, remplissage 20–25 % | idem |

### Profil PLA « sans warp » (pièces grandes et plates : 92.5 × 71 / 92.5 × 73 mm)

Le PLA ne warp pas à cause de la température du lit en soi : il warpe si **la couche
qui touche le lit reste molle** (lit trop chaud, proche de la Tg ≈ 60 °C), si
**l'adhérence est insuffisante** (lit sale, première couche mal écrasée) ou si
**les couches du dessus refroidissent trop vite** (ventilo à 100 % dès le départ,
courant d'air, pièce non enfermée). Un lit à 50 °C n'est donc pas « trop chaud » :
si ça a warpé à 50 °C, corriger d'abord l'accroche et le refroidissement.

| Réglage | Valeur conseillée | Remarque |
| --- | --- | --- |
| Température buse | 210 °C (1ʳᵉ couche) / 205 °C ensuite | plage PLA standard 200–215 °C |
| Température lit | **45–50 °C** (max 55, jamais > 60) | 0 °C possible seulement avec une bonne accroche (colle bâton sur verre, PEI texturé propre) ; sur verre nu, 0 °C ne tient pas |
| Accroche | colle bâton (UHU/Bâton) ou PEI texturé nettoyé à l'IPA | ne pas toucher la surface avec les doigts |
| Jupe / bordure | **brim 6–8 mm** (pièce 1), 3–5 mm (pièce 2) | + « oreilles de souris » (pastilles Ø10) aux 4 coins si le trancheur le permet |
| 1ʳᵉ couche | hauteur 0.2 mm, débit 105–110 %, buse 20–25 mm/s | bien écraser (Z-offset / première couche) |
| Ventilo pièce | **0 % pour les 3–4 premières couches**, puis 50–60 % (PLA) | si ça warpe encore, rester à 50 % et fermer/brider |
| Ventilo en fin de print | 0 % | laisser refroidir sur le lit, ne pas démouler chaud |
| Hauteur de couche | 0.20 mm | 3–4 premières couches pleines |
| Périmètres | 3–4 (paroi 3.45 mm comblée par le « fill gaps ») | activer le remplissage des fentes |
| Remplissage | 15–20 % gyroïde | pièces peu volumineuses (29 + 11 cm³) |
| Vitesse | 40–50 mm/s (parois 30–35, ponts 25) | accélérations douces ; pas de 150 mm/s sur ces pièces |
| Courants d'air | imprimante fermée ou draft shield | fermer fenêtres/porte, pas de clim ni de ventilateur de bureau |
| Refroidissement interne | pas de « temps de refroidissement mini » agressif | laisser le trancheur gérer |

Astuce : imprimer la pièce 1 (fond plein 2 mm + 6 fentes de ventilation) **avec le fond
sur le lit** et la pièce 2 **plaque à plat, rebords en haut** ; les 6 fentes du fond
agissent déjà comme des « fentes de décharge » qui limitent le warp.
Si le PLA est un PLA soyeux / métallisé / « PLA+ » chargé, il warpe davantage : baisser
le lit à 45 °C et ajouter la colle.

## Points à valider / limites

* **Conçu pour le Raspberry Pi 5** (c'est la cible du kit) : toutes les cotes
  d'ouvertures (USB-C 11.2 / micro-HDMI 25.8 et 39.2 mm, USB-A à 29.1 / 47.0 mm,
  RJ45 sur Y 0..21.3, carte micro-SD sur Y 22.2..33.7, trous 58 × 49 mm à 3.5 mm des
  bords) proviennent du *Raspberry Pi 5 mechanical drawing* officiel
  (`datasheets.raspberrypi.com`) et ont été recoupées avec la photo du *product
  brief* Pi 5. Les jeux sont volontairement justes (0.3 mm sur le PCB, 0.4–0.6 mm
  sur les connecteurs) : c'est prévu pour du Pi 5, pas pour un Pi 4.
* **Refroidisseur actif Pi 5 non supporté** : il ne reste que 1.4 mm au-dessus des
  connecteurs USB-A ; un dissipateur plat (≤ 17 mm au-dessus du PCB) passe, pas
  l'Active Cooler officiel.
* **Nappe GPIO** : la fente arrière (X 8..57, Z 12..17) laisse passer une nappe mais
  la hauteur sous le plateau (9 mm au-dessus du header) interdit un connecteur IDC
  droit ; prévoir une nappe à sortie rasante ou utiliser les GPIO libres.
* **EVM** : pose libre dans la poche (aucun clip). Si l'ensemble doit être transporté,
  ajouter un élastique ou une patte de retenue ; l'entretoise M2 de la carte
  DSI-DLP160CP se reprend sur l'EVM.
* Le plateau est centré sur le Pi ; si la nappe FFC DSI est trop courte selon
  l'orientation choisie pour l'EVM, pivoter l'EVM de 180° dans la poche (poche
  symétrique).
