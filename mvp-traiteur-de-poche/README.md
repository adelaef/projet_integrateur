# Traiteur de poche (MVP cliquable)

Version simplifiée du portail métier : un écran par rôle, pour jouer les 9 flux de la démo.
Une seule page HTML, sans installation. Elle ne dépend pas du portail Django et ne le modifie pas.

- **En ligne :** https://claude.ai/artifact/At1t9dVpLC9fzvgHmV1cke (synchronisation entre téléphones et devis PDF).
- **En local :** ouvrir `index.html` dans un navigateur. Les données restent alors sur l'appareil, sans synchronisation ni PDF.

Toutes les données sont fictives. Aucun Odoo, Shyfter ou Peppol réel n'est appelé.

## Règles différentes du portail, à trancher en équipe

| Règle | Ce MVP | Portail (`portail/rules.py`, `portail/services.py`) |
|---|---|---|
| Serveurs | 1 pour 15 convives | 1 pour 25 |
| Modification sans accord | ± 15 personnes, jusqu'à J-8 | accord des départements concernés à chaque fois |
| Arbitrage de la direction | après un refus | après un refus, à moins de 5 jours ou si la hausse dépasse 30 % |

Les valeurs du MVP se changent dans le rôle « Administrateur ».
