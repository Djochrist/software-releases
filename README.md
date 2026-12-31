# Software releases

[Catalogue et téléchargements](https://djochristk.com/logiciels) · [Intégration](AGENTS.md)

[TypeError — vérifier les mises à jour](https://djochrist.github.io/software-releases/typeerror/) · Canal officiel Uptodown (Windows x64).

[TypeError pour Linux — préparation et mises à jour APT et DNF](LINUX.md)

## Contrôles du backend TypeError

Le workflow [TypeError backend checks](https://github.com/Djochrist/software-releases/actions/workflows/typeerror-backend.yml) contrôle les trois routes publiques de production sur https://typeerror-backend.vercel.app : health, releases, downloads. Il vérifie le contrat JSON, les formats autorisés, les URL officielles, les empreintes déclarées et les en-têtes HTTP. Lancer manuellement après un déploiement backend ou automatiquement lors d'un changement du catalogue ou de ce workflow. Aucun jeton, secret, code serveur privé ou artefact du backend n'est transmis au dépôt public. Les tests unitaires du serveur, y compris la vérification cryptographique réelle, restent exécutés par Vercel avant déploiement. Un résultat pending sans binaire publié est un état valide et non une panne. Un succès des contrôles HTTP ne constitue pas un audit de sécurité complet.
