# TypeError • Canal Linux x86-64

Le canal Linux est indépendant de typeerror-uptodown et du catalogue historique. Le jeu lit linux/latest.txt. Le contenu initial none et le catalogue null indiquent qu’aucune version Linux n’est publiée. Ne jamais annoncer une version avant disponibilité des paquets signés. Les contrôles de la page sont exécutés par node --test ci/test_update_channel.mjs.

## Préparation sur un poste de signature isolé

Utiliser un clone à jour et les trois fichiers validés, hors dépôt. Le générateur a été testé sur Fedora 44 avec Python 3, dpkg-dev, rpm-sign, GnuPG et createrepo_c. Vérifier la provenance des trois binaires et l’identité de la clé de production par un canal indépendant. La clé doit être utilisable par GnuPG et rpmsign sur le poste. Ne jamais importer une clé privée dans le dépôt. L’outil ne lit pas les secrets GitHub Actions.

```sh
export RELEASE_KEY=25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060
python3 ci/linux_repo.py /chemin/vers/binaires /chemin/neuf/linux 1.0.0 2
```

L’entrée contient typeerror_1.0.0-2_amd64.deb, typeerror-1.0.0-2.x86_64.rpm et typeerror-1.0.0-linux-x86_64.tar.gz. Le RPM est signé sur une copie avant calcul des empreintes. La sortie comprend les clés publiques, les index signés, le catalogue signé et l’indicateur de version. Tester avec APT et DNF avant diffusion. Un échec peut laisser une sortie partielle. Recommencer dans un dossier neuf. Pour les essais, --test impose une autre empreinte et une sortie hors dépôt. Ne jamais diffuser cette sortie.

## Distribution sur GitHub Releases

Le workflow prepare.yml et les outils mono-fichier restent réservés aux autres canaux. La compilation Linux a déjà produit un lot complet. Son canal typeerror-linux utilise un tag distinct et conserve les approbations de livraison. Ne pas réutiliser une release existante.

1. Vérifier les droits, les empreintes, les tests et obtenir les approbations de production. Conserver la révision source dans le dossier privé de validation.
2. Pour la première version, préparer dans GitHub Releases un brouillon typeerror-linux-v1.0.0 avec les trois fichiers venant de la sortie signée. Utiliser le DEB dans apt/pool, le RPM signé dans rpm et l’archive à la racine. Ne joindre aucun dossier de travail. Comparer les trois SHA-256 au catalogue. Après accord, publier le lot complet, sans changer le tag Windows.
3. Depuis ce dépôt, exécuter `python3 ci/check_linux.py /chemin/neuf/linux` avec gh connecté en lecture. Le contrôle exige les trois empreintes GitHub, la bonne clé et les index signés. En cas d’échec, suspendre la mise en ligne du catalogue et investiguer.
4. Après réussite, livrer ensemble dans docs/linux les métadonnées et les dépôts apt et rpm de la sortie signée. L’archive TAR.GZ reste sur GitHub Releases. Ne pas modifier docs/catalog.json ni docs/typeerror/latest.txt. Vérifier Pages puis relancer le workflow Documentation du site pour renouveler son snapshot. Les téléchargements via APT ou DNF ne figurent pas dans les compteurs GitHub Releases.

## Installation après activation du canal

Vérifier l’empreinte de la clé publiée sur une source indépendante avant de lui faire confiance. La clé de test ne doit jamais être installée sur un système utilisateur.

### Ubuntu et Debian

```sh
set -eu
base=https://djochrist.github.io/software-releases/linux
tmp=$(mktemp)
curl -fsS "$base/release.gpg" -o "$tmp"
test "$(gpg --show-keys --with-colons "$tmp" | awk -F: '/^fpr:/{print $10;exit}')" = 25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060
test "$(gpg --show-keys --with-colons "$tmp" | grep -c '^pub:')" = 1
sudo install -Dm644 "$tmp" /etc/apt/keyrings/typeerror.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/typeerror.gpg] $base/apt stable main" | sudo tee /etc/apt/sources.list.d/typeerror.list
sudo apt update
sudo apt install typeerror
```

Ensuite, utiliser le gestionnaire de mises à jour habituel ou sudo apt update puis sudo apt install --only-upgrade typeerror. Vérifier la provenance avec apt policy typeerror si un ancien dépôt est encore actif.

### Fedora

Créer /etc/yum.repos.d/typeerror.repo avec ce contenu après publication.

```ini
[typeerror]
name=TypeError
baseurl=https://djochrist.github.io/software-releases/linux/rpm/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://djochrist.github.io/software-releases/linux/release.asc
```

Exécuter sudo dnf install typeerror et contrôler l’empreinte affichée avant acceptation. Les mises à jour passent ensuite par sudo dnf upgrade typeerror.

### Archive

Extraire dans un nouveau dossier puis lancer TypeError/TypeError. Les bibliothèques SDL2, SDL2_image, SDL2_ttf, SDL2_mixer et libcurl ainsi que les certificats système doivent être disponibles. Le profil reste dans le répertoire personnel. L’archive ne configure aucun dépôt.

## Préparation de TypeError 1.1.0

La version de stabilisation 1.1.0 est préparée dans le dépôt privé TypeError. Le lot Linux de cette version doit être reconstruit et testé ; ne pas réutiliser les binaires 1.0.0. Les trois fichiers attendus pour la révision 1 sont `typeerror_1.1.0-1_amd64.deb`, `typeerror-1.1.0-1.x86_64.rpm` et `typeerror-1.1.0-linux-x86_64.tar.gz`. La recette privée, le paquet RPM et le catalogue doivent partager cette version et cette révision. Après validation de tous les droits et des tests, préparer le lot signé avec `ci/linux_repo.py` en indiquant la version 1.1.0 et la révision 1. Le tag correspondant est `typeerror-linux-v1.1.0`. Ne pas modifier les anciennes livraisons ni publier un lot partiel.

Pour Windows, utiliser le workflow Préparer une livraison, canal technique typeerror-uptodown, cible windows-x64-10, version 1.1.0, mode package (pas publish), et une révision source approuvée. Vérifier le nouvel installateur et son empreinte, les licences embarquées et le résultat antivirus avant toute décision de publication. Le canal technique historique n'implique pas un hébergement sur Uptodown. Aucun fichier 1.1.0 n'est déclaré disponible par cette procédure.

## Livraison 1.2.1

Voir [la procédure de signature 1.2.1](TYPEERROR-1.2.1.md). Ne pas relancer les workflows historiques 1.1.0.
