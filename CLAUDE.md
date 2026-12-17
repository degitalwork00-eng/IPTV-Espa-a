# IPTV España — site Espagne (es-ES), mode big

Site statique généré en Python. Skill : iptv-website-master (images : iptv-image-library, générées avec Canva Pro).

## Règles
- Ne jamais modifier le HTML généré à la main. Modifier `site-config.json`, `content/pages/*.html`, `assets/site.css`, `assets/site.js` ou `tools/build.py`, puis lancer `python3 tools/build.py` et `python3 tools/check.py`.
- Domaine : https://iptv-es.store (apex). `base_url` dans `site-config.json`. Redirections 301 www.iptv-es.store et iptv-espa-a.vercel.app → apex dans `vercel.json`. Domaine connecté à Vercel le 17 déc. 2026, vérifié live (www → apex OK).
- Mapping validé (17 déc. 2026) : `keywords.csv` (un mot-clé = une page). Exclusions : `keywords-excluidas.csv`. Walid a confirmé LaLiga et la TDT espagnole (noms de chaînes TDT autorisés, liste dans `site-config.json` → `tdt`).
- Focus keyword max 5 fois dans le texte visible (hors header/footer), vérifié par `tools/check.py` (compte aussi l'ordre inversé des mots-clés à 2 mots).
- Attention : la marque « IPTV España » contient le focus de la home ; éviter de répéter la marque dans le texte de la home.
- Articles de blog : pas de FAQ. Pages normales : 3 FAQ liées au focus.
- Avis : max 3, vrais avis de Walid (Jimmy, Ahmad, Angeline), traduits en espagnol.
- Pas d'EPG, replay, VPN, chaînes autonomiques ou autres ligues annoncés tant que Walid ne les confirme pas.
- Prix, chiffres, paiement, remboursement, adresse légale : modèle universel fixe (voir skill).

## Identité
- Logo : « ñ » (tilde sur un n en forme d'écran), dégradé rouge #E5484D → safran #F4B43A sur aubergine #150E1D.
- Polices : Bricolage Grotesque (titres), Manrope (texte).
- Hero : image plein écran + panneau verre à gauche.

## Images
Générées avec Canva Pro le 17 déc. 2026 : IPTV-ES-0002 à 0025 (0001 remplacée par 0025). Fiches dans `images-licences/` et dans la bibliothèque iptv-image-library (catalog.csv + usage-log.csv). Ne pas les réutiliser sur un autre site.
