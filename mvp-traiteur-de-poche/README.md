# Traiteur de poche (MVP cliquable)

Version simplifiée du portail métier : un écran par rôle, pour jouer les 9 flux de la démo.
Une seule page HTML, sans installation. Elle ne dépend pas du portail Django et ne le modifie pas.

- **En ligne :** https://claude.ai/artifact/At1t9dVpLC9fzvgHmV1cke (synchronisation entre téléphones et devis PDF).
- **En local :** ouvrir `index.html` dans un navigateur. Les données restent alors sur l'appareil, sans synchronisation ni PDF.

Toutes les données sont fictives. Aucun Odoo, Shyfter ou Peppol réel n'est appelé.

## Règles communes avec le portail

L'équipe a retenu les règles de ce MVP, reprises dans `portail/rules.py` : 1 serveur pour 15 convives,
modification sans accord de ± 15 personnes jusqu'à J-8, arbitrage de la direction seulement après un refus.

Le portail reprend aussi : 2 chauffeurs par événement, 15 % de supplément sur les couverts ajoutés hors CGV
et l'accord des 4 équipes. Restent propres au MVP : les prix de démonstration, l'acompte et les frais d'annulation.
