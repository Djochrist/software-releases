# Livraison commune

Ce dépôt est public. Ne jamais y copier de sources applicatives, recettes privées, journaux de compilation, clés secrètes, symboles ou fichiers de configuration des applications. Les archives automatiques GitHub ne contiennent que ce dépôt. Aucun calcul sur Actions privé.

## Compilation

Identifiants stables `uptone`, `sansfiltre`, `typeerror`, puis un identifiant minuscule unique par nouveau produit. Chaque produit suit sa propre suite X.Y.Z croissante. Ne travailler que sur une révision privée terminée et approuvée.

Utiliser un compte local isolé sans accès en écriture au dépôt public et sans trousseau de publication. Sur chaque hôte natif avec les SDK du projet, ajouter au projet privé un `build.private.json`. Chaque clé de cible contient `steps` (liste de commandes sous forme de tableaux d’arguments, sans shell implicite) et `output` (chemin du binaire final inédit). Réutiliser les scripts existants et verrouiller les dépendances. Depuis la racine privée, lancer `python /chemin/build.py cible`. Ce lanceur ne crée pas de bac à sable. Contrôler contenu, compatibilité réelle et signatures avant transfert des seuls binaires vers le poste de publication.

## Publication

Sur Ubuntu, clone dédié de main à jour, Python 3.11+, git, gh authentifié en écriture sur ce seul dépôt, GnuPG, dpkg-dev et apksigner pour Android. Définir RELEASE_KEY avec l’empreinte complète de la clé de signature dédiée protégée et sauvegardée hors dépôt. Vérifier son identité publique avant export. Garder la même clé. Préparer tous les fichiers d’une version ensemble dans un répertoire externe et immuable.

- Android accepte android-arm64-v8a-api24.apk, armeabi-v7a, x86_64 ou universal selon les ABI. Indiquer le niveau API minimal. Pour Uptodown, privilégier un APK universel autonome signé, conserver package, certificat et versionCode croissant. Soumettre le binaire final depuis le compte éditeur.
- Windows accepte windows-x64-10.exe, x86 ou arm64 et MSI. Le dernier champ indique la version minimale. Vérifier Authenticode sur Windows avant transfert.
- Ubuntu accepte ubuntu-amd64-24.04.deb, arm64, armhf ou i386. Version interne X.Y.Z, nom de paquet stable et unique par application. Limite de 100 Mo par DEB et capacité Pages à surveiller.

Lancer `python3 release.py identifiant X.Y.Z /chemin/fichier ...` une seule fois par version, sans publication concurrente. Le script crée un commit local, charge les fichiers dans un brouillon GitHub, publie la release puis pousse le catalogue signé et les index. Après interruption inspecter git status, git log et gh release view pour le tag identifiant-vX.Y.Z. Compléter les fichiers manquants, vérifier les sommes, publier le brouillon puis pousser le commit. Ne jamais forcer main.

## Mises à jour

Le site /logiciels lit docs/catalog.json via /logiciels.json. Chaque entrée associe app, version et files (target sans extension, url, sha256). L’ordre est décroissant par application. Intégrer au client la clé publique release.gpg vérifiée hors bande. Vérifier la signature détachée catalog.json.sig sur les octets bruts avant lecture. Toute erreur annule la mise à jour. Le client de référence `python update.py identifiant versionInstallée cible cheminCléPublique` retourne la première version supérieure pour cette cible exacte ou null. Sur mobile utiliser la bibliothèque OpenPGP du projet et choisir une ABI compatible avec API minimale admissible. Télécharger après accord, vérifier SHA-256 et signature native avant ouverture de l’installateur système. Ne jamais rétrograder.

GitHub Pages est activé depuis main /docs. Après première publication DEB, installer docs/release.gpg après contrôle d’empreinte dans /etc/apt/keyrings/djochrist.gpg. Exemple de ligne sources.list pour Ubuntu 24.04 amd64, adapter série et architecture.

```
deb [arch=amd64 signed-by=/etc/apt/keyrings/djochrist.gpg] https://djochrist.github.io/software-releases/apt/24.04 stable main
```

## Reprise

Site /logiciels déployé, catalogue initial vide. Tests locaux de signature temporaire et d’indexation effectués hors dépôt. Pages actif, catalogue JSON vérifié. Clé publique de production publiée dans docs/release.gpg. Premières versions à fournir. Aucun projet applicatif modifié. À la première livraison, vérifier la release, le catalogue signé, apt update et le parcours de mise à jour sur les systèmes ciblés.

## Signature sur le poste Ubuntu de Djochrist

Dans le terminal de publication, configurer le trousseau de production avant release.py. Vérifier la présence de la clé secrète correspondante.

```bash
export GNUPGHOME="$HOME/Djochrist-Keys/GPG/production"
export RELEASE_KEY=25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060
gpg --list-secret-keys "$RELEASE_KEY"
```
