# 🔋 Guide Matériel & Alimentation de Terrain - PiSprinter

Ce guide vous donne les meilleures recommandations pour transformer votre Raspberry Pi 3 Model B en un véritable outil de poche robuste et nomade.

---

## 1. Options d'Alimentation Portable

Le Raspberry Pi 3 Model B v1.2 consomme environ **2,0 W à 2,8 W** en fonctionnement (CPU modéré, Wi-Fi actif, `eth0` actif).

### Option 1 : Splitter PoE Micro-USB (Recommandée pour techniciens réseau) ⭐
Si vous testez régulièrement des baies de brassage avec des switches PoE (802.3af / 802.3at) :
* Utilisez un **Splitter PoE actif 48V vers 5V / 2.4A (Micro-USB)**.
* **Avantage :** Vous n'avez besoin d'**aucune batterie** ! Le simple branchement du câble RJ45 sur le port PoE alimente le PiSprinter tout en effectuant le test.
* Coût : ~8 à 12 € sur les boutiques spécialisées ou Amazon.

### Option 2 : Batterie externe (Powerbank 5V)
* Une batterie portable classique de 5 000 mAh offre entre **6 et 8 heures d'autonomie continue**.
* Une petite batterie ultra-compacte (format "bâton" 2 500 à 3 000 mAh) suffit pour 2 à 3 heures de tests intensifs.
* Assurez-vous que la batterie peut délivrer au moins **2,0 A à 2,4 A sous 5V**.

---

## 2. Optimisation du Temps de Démarrage (Boot Rapide)

Pour que votre PiSprinter soit prêt à tester en moins de 15 secondes :

1. **Utiliser Raspberry Pi OS Lite :**  
   L'absence d'interface graphique (X11 / Wayland / Chromium) réduit considérablement l'empreinte mémoire et le temps d'initialisation.
2. **Désactiver les modules inutilisés dans `/boot/firmware/config.txt` (ou `/boot/config.txt`) :**
   ```ini
   # Désactiver l'interface audio et HDMI (si headless)
   dtparam=audio=off
   dtoverlay=disable-bt
   ```
3. **Désactiver les services système secondaires :**
   ```bash
   sudo systemctl disable keyboard-setup.service
   sudo systemctl disable apt-daily.timer
   sudo systemctl disable apt-daily-upgrade.timer
   ```

---

## 3. Boîtiers et Ergonomie de Terrain

* **Boîtier avec passe-câbles :** Privilégiez un boîtier plastique robuste ou un boîtier imprimé en 3D avec fenêtre pour observer la LED rouge d'alimentation et la LED verte d'activité disque.
* **Bouton d'arrêt physique (optionnel) :**  
  En plus du bouton d'arrêt sur l'interface Web, il est possible de brancher un petit bouton poussoir entre la broche GPIO 3 (Broche physique 5) et la masse (GND) pour réveiller ou éteindre le Pi d'une simple pression.
