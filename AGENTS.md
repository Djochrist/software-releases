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

## Préparation locale avant livraison

Le test GPG local a été confirmé par le propriétaire. Depuis un clone dédié de software-releases, exécuter `python3 release.py --check-key` pour comparer l’export du trousseau local à docs/release.gpg sans publication. Les valeurs ci-dessus sont les valeurs par défaut du script. Le contrôle de présence ne teste pas la phrase de passe.

Pour Uptone et SansFiltre, compiler la variante de distribution directe non signée sur la machine de compilation avec build.py et la recette privée. Transférer uniquement le résultat validé. Sur Ubuntu, utiliser OpenSSL et les outils Android SDK Build Tools 35 ou ultérieurs dans le PATH. Sur le poste de signature, placer signing.jks et certificate.pem sous ~/Djochrist-Keys/Android/Uptone ou SansFiltre. Pour les futures applications, utiliser le dossier et l’alias en minuscules correspondant à leur identifiant.

Exemple pour un APK universel avec API minimale 24, à adapter au binaire réel.

```bash
python3 release.py --sign-apk uptone /chemin/unsigned.apk /chemin/android-universal-api24.apk
```

Cette commande aligne, signe et vérifie le certificat sans publier. Saisir le mot de passe dans le terminal. Conserver le certificat de référence de la première livraison. Contrôler aussi applicationId, versionCode, ABI et API minimale. La publication séparée via release.py vérifie à nouveau le certificat et contrôle la signature du catalogue avec gpgv. TypeError utilise le parcours Windows. Les recettes privées et le premier essai complet restent à valider avec les applications terminées.

## Compilation distante sans ordinateur personnel

Modèle préparé dans ci/azure-pipelines.yml, non activé et non exécuté. Utiliser un projet Azure DevOps privé avec capacité hébergée gratuite confirmée. Autoriser uniquement le dépôt privé concerné, en lecture pour la compilation. Après la fin du développement, copier le modèle à la racine de chaque dépôt privé, adapter les SDK et ajouter build.private.json. Créer un pipeline à partir de ce YAML. Restreindre la création des tags de livraison aux responsables et limiter la lecture des journaux et artefacts.

Le tag release/android-universal-api24/v1.2.3 sélectionne la recette android-universal-api24 et fournit APP_VERSION=1.2.3. Adapter la cible à la compatibilité réelle. Windows utilise par exemple windows-x64-10 pour TypeError. Le pipeline conserve un seul binaire dans le projet privé. Aucun secret de signature ou droit de publication dans ce pipeline.

À terminer après connexion du fournisseur : pipeline de signature et publication distinct, sous contrôle du propriétaire, sans exécution du code des applications. Vérifier provenance, identité et version des binaires. Protéger les clés et limiter les droits GitHub au dépôt de distribution. Valider sur la première livraison autorisée.

## GitHub Actions — parcours prioritaire

Le modèle Azure reste une alternative inactive. Les workflows GitHub sont manuels et ne doivent servir qu’aux versions des logiciels distribués par ce dépôt. Vérifier l’éligibilité et les conditions GitHub avant utilisation. Les journaux, les paramètres de lancement et les artefacts du dépôt public sont publics.

1. Dans Actions, lancer « Vérifier la distribution » sur main. Aucun secret nécessaire. Ce contrôle ne compile pas les applications.
2. Après revue du projet terminé, créer dans Settings → Environments un environnement par application (sources-uptone, sources-sansfiltre, sources-typeerror). Limiter le déploiement à la branche main, protéger cette branche et revoir chaque modification des workflows. Ne pas autoriser de tag comme branche de déploiement.
3. Créer deux secrets obligatoires dans chaque environnement : SOURCE_REPO contient Djochrist/nom-du-dépôt et SOURCE_TOKEN un jeton finement limité à ce seul dépôt privé avec Contents en lecture seule et une expiration courte. Par défaut, le formulaire source=main récupère le dernier commit de refs/heads/main au moment du fetch après autorisation du job, puis compile cette révision détachée. SOURCE_COMMIT est facultatif, utilisé uniquement avec source=pinned pour reproduire une révision approuvée (SHA complet de 40 caractères). Les anciens secrets SOURCE_COMMIT sont ignorés en mode main. Ne jamais placer ces valeurs dans les entrées du formulaire. Ne donner aucun droit de publication ou de signature au job de compilation. Protéger main du dépôt source et n'y intégrer que du code revu.
4. Vérifier build.private.json sur la révision privée. Préparer une recette autonome qui utilise APP_VERSION et les SDK de l’image. Pas de sous-modules privés ou de Git LFS dans ce parcours initial. N’exécuter que du code et des dépendances de confiance. Masquer les sorties ne protège pas contre un programme malveillant connecté au réseau. Ne pas activer les traces de débogage.
5. Lancer « Préparer une livraison » sur main avec l’application, la cible et la version. Un seul binaire par exécution. L’artefact livraison-chiffree contient delivery.gpg chiffré pour la clé publique du dépôt, avec une rétention demandée d’un jour. La vérification du format est sommaire. Contrôler le contenu final avant diffusion.

État de reprise : fichiers relus sur GitHub, aucune compilation exécutée. Les workflows nécessitent encore un essai réel. La signature distante et le passage automatique à la publication restent à intégrer dans un environnement indépendant protégé, après validation du parcours de compilation. Ne jamais transmettre les clés privées aux scripts de compilation.

## Signature distante et publication GitHub

Les trois accès de lecture ont réussi au contrôle 52187089301. Aucun code applicatif compilé. Le workflow prepare.yml propose maintenant trois modes. Le contrôle précédent check-access.yml reste indépendant.

- `check` par défaut saute la compilation, teste une signature GPG et le déchiffrement d’un message aléatoire, puis pour Android la correspondance du certificat et la capacité à signer une requête de certificat. Aucune publication.
- `build` produit uniquement le binaire chiffré. Les secrets de signature restent inaccessibles au job.
- `publish` compile puis utilise un autre runner Ubuntu pour déchiffrer, vérifier et publier une seule cible par version. Approbation du propriétaire dans signature-uptone, signature-sansfiltre ou signature-typeerror. Le job récupère exclusivement l’artefact de la même exécution. Vérifier la révision du workflow et la provenance de la compilation avant chaque approbation. Pour Android, contrôler ABI et versionCode dans la recette privée avant signature. Pour Windows le catalogue est signé GPG, Authenticode reste externe. Pour une même version multiarchitecture utiliser release.py avec tous les fichiers sur un poste sûr.

### Installation unique par environnement

Depuis un clone vérifié de ce dépôt sous Ubuntu, avec gh connecté en administrateur Djochrist, lire ci/configure.sh puis lancer `bash ci/configure.sh uptone`. Remplacer uptone par sansfiltre ou typeerror selon le besoin. Le script propose une règle contre suppression et push forcé si main est sans protection. Cette règle permet toujours les commits ordinaires. Conserver les accès en écriture strictement limités. Le script crée l’environnement si absent et exige la restriction à main et une approbation par Djochrist. Si un environnement vide existe déjà, y configurer manuellement ces deux protections avant de relancer.

Confirmer le transfert uniquement après revue. La clé privée GPG et sa phrase de passe sont confiées à GitHub, ainsi que le JKS Android, son mot de passe et son certificat pour les applications mobiles. Le script utilise gh secret set via entrée standard. Base64 sert au transport. Les secrets sont accessibles en clair durant le job autorisé. Ne jamais approuver un workflow modifié sans revue. Conserver les sauvegardes hors GitHub. JKS_PASSWORD ouvre le magasin et JKS_KEY_PASSWORD déverrouille la clé privée. Si ce second secret est absent, le script utilise le mot de passe du magasin. Relancer --android-only pour actualiser les deux après contrôle local.

Lancer Préparer une livraison sur main en mode check, choisir l’application, laisser cible et version vides, puis examiner Review deployments. Le mode permissions vérifie le push à blanc et demande une actualisation réelle de Pages sans utiliser les secrets. Contrôle réussi dans l’exécution 52200322538. Le mode publish utilise le GITHUB_TOKEN temporaire pour Git et Releases et demande explicitement la reconstruction de Pages après le push. Aucun PUBLISH_TOKEN personnel requis. Les identifiants Android sont contrôlés par empreinte dans ci/sign.py, avec priorité à ANDROID_PACKAGE si déjà défini. Utiliser une version X.Y.Z inédite. Vérifier l’état du dépôt et des releases en cas d’interruption.

Les environnements de signature sont configurés avec approbation du propriétaire.

### Transition vers les clés Android de production

Lors des compilations Android distantes, le script installe ci/unsigned.gradle dans un répertoire de configuration Gradle temporaire et désactive la signature du type release. Conserver GRADLE_USER_HOME et utiliser la tâche :app:assembleRelease. Déclarer dans build.private.json le chemin de sortie Gradle se terminant par -unsigned.apk. La signature intervient sur le runner de publication avec le JKS vérifié pour chaque application. Les installations signées avec une ancienne clé peuvent nécessiter sauvegarde des données puis réinstallation.

Reprise — Contrôles GitHub réussis pour Uptone (52198188639), SansFiltre (52198199515) et TypeError (52194374856). Signature GPG et déchiffrement validés, ainsi que les clés et certificats Android des deux applications mobiles. Conserver les secrets actuels. Prochaines étapes après finalisation des projets : valider build.private.json et la révision source (main par défaut, SOURCE_COMMIT en mode pinned), tester build puis vérifier la première livraison réelle. Aucun APK ou exécutable signé lors de ces contrôles.

## Canal officiel TypeError pour Uptodown

L'identifiant de distribution `typeerror-uptodown` est distinct du canal historique `typeerror`. Il réutilise uniquement les environnements existants `sources-typeerror` et `signature-typeerror`, sans copie ni rotation des secrets. La cible autorisée est `windows-x64-10` (EXE uniquement). Les entrées et tags historiques ne sont ni supprimés ni remplacés ; la nouvelle entrée est ajoutée au catalogue signé sous son propre identifiant. Le client de mise à jour historique filtre toujours sur `typeerror`.

Première édition : version `1.0.0`, tag `typeerror-uptodown-v1.0.0`. Dans Actions > Préparer une livraison, sélectionner le canal, la cible et la version, puis utiliser d'abord le mode build (sans publication). Examiner l'installateur sur Windows et terminer les conditions du guide privé docs/RELEASE_VALIDATION.md, notamment les droits des ressources. Le mode publish nécessite ensuite l'approbation de l'environnement signature-typeerror et une révision source approuvée ; utiliser pinned pour reproduire la même révision. La signature GPG du catalogue n'est pas une signature Authenticode de l'EXE. La publication sur GitHub ne soumet pas automatiquement le fichier à Uptodown : la soumission est manuelle depuis le compte éditeur.

Ne lancer aucune compilation ou publication si les conditions d'utilisation gratuite ne sont pas confirmées. Le nouveau canal ne modifie pas le catalogue existant avant sa première publication réelle.

## Vérification de mise à jour TypeError

Page publique : https://djochrist.github.io/software-releases/typeerror/ . Le jeu ouvre cette page sur demande avec installed=X.Y.Z et platform=windows-x64-10 (autres plateformes : other). Elle compare les versions stables numériquement, filtre strictement typeerror-uptodown, refuse les URL ou sommes invalides et n'offre aucun retour à une version plus ancienne. Aucun téléchargement automatique, aucune exécution et aucune donnée de profil transmise. Les fichiers de la page sont locaux au dépôt, sans dépendance supplémentaire. Tests : node --test ci/test_update_channel.mjs.

Le workflow de publication signe et vérifie le catalogue avec GPG ; le navigateur vérifie la provenance HTTPS et la structure uniquement, pas la signature GPG. Pour vérifier indépendamment, télécharger catalog.json, catalog.json.sig et release.gpg, vérifier l'empreinte de la clé par une source de confiance (25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060), puis lancer gpgv --keyring /chemin/absolu/release.gpg catalog.json.sig catalog.json. Comparer ensuite SHA-256 du fichier téléchargé avec l'entrée vérifiée. Une installation automatique future exige une vérification cryptographique embarquée et des tests de mise à niveau avant activation.

### Notification native TypeError

Le fichier docs/typeerror/latest.txt contient une seule version stable ou none. Il est calculé à partir du catalogue lors d'une publication typeerror-uptodown, dans le même commit. Le jeu peut le consulter en HTTPS pour une indication de disponibilité uniquement. Le fichier texte n'est pas une autorisation cryptographique de télécharger ou d'exécuter quoi que ce soit ; la validation du catalogue et du binaire reste nécessaire. Les autres canaux ne modifient pas cette indication. Tests : python3 ci/test_update_hint.py.

### Installation du compilateur Inno Setup

Le canal typeerror-uptodown télécharge Inno Setup 6.7.4 depuis sa publication officielle GitHub (jrsoftware/issrc), vérifie le SHA-256 épinglé et la signature Authenticode de Pyrsys B.V., puis vérifie la version d'ISCC. Chocolatey n'est plus utilisé pour cette étape : la version requise n'y était pas disponible. Aucun changement aux clés de signature du projet ni aux releases existantes. Vérifier les conditions de licence d'Inno Setup applicables avant utilisation commerciale.

## Export direct TypeError après compilation

Dans prepare.yml, le mode package est réservé à typeerror-uptodown. Il compile une seule fois la révision choisie, puis, après approbation de signature-typeerror, déchiffre exclusivement l'artefact de la même exécution. Le ZIP public contient uniquement l'EXE et son SHA-256, pendant un jour. Il ne crée ni release ni modification du catalogue et n'exécute pas l'installateur dans le job de signature. Les droits de publication et les secrets de source restent séparés. Vérifier les droits de diffusion avant approbation. L'ancien workflow recover-typeerror.yml est réservé à son ancien artefact épinglé et ne doit pas être utilisé pour la nouvelle compilation.

## TypeError — intégration et déploiement centralisés

Utiliser uniquement Actions de Djochrist/software-releases sur main. Conserver la configuration de signature existante. Interdire les branches autres que main pour chaque environnement, limiter les droits et contrôler toute modification des workflows. Ne jamais publier les valeurs des secrets dans les journaux, les tickets ou les entrées manuelles.

- `prepare.yml` reste le point d’entrée Windows. Le mode de contrôle ne publie pas de version.
- `typeerror-private.yml` se lance manuellement par Djochrist. Sélectionner `game-linux` pour compiler et lancer CTest dans sources-typeerror. La signature des paquets Linux reste séparée selon LINUX.md. Sélectionner `api` pour tester le backend dans sources-typeerror-api. Configurer SOURCE_REPO et SOURCE_TOKEN dans chaque environnement de sources, avec accès en lecture au seul dépôt concerné. Le mode `api-production` relance les tests puis utilise deploy-typeerror-api avec VERCEL_TEAM_ID et VERCEL_TOKEN pour déployer la même révision sur le projet existant. Réserver ce mode à une révision approuvée. Les tests privés ne produisent aucun artefact ni sortie détaillée.
- `typeerror-site.yml` vérifie le catalogue, les réponses de production et le site bilingue. Déclenchement manuel, quotidien à 04 h 21 UTC et sur les changements concernés de ce dépôt. Un push dans le dépôt de documentation ne déclenche pas immédiatement ce workflow. Pour actualiser rapidement le site, lancer le workflow manuellement.
- Pour le premier transfert, créer typeerror-pages avec DOCS_PAGES_TOKEN limité à Contents en écriture sur Djochrist/typeerror-docs. Lancer le workflow du site avec publish activé. Vérifier la branche gh-pages obtenue, puis choisir cette branche et le dossier racine dans Settings → Pages du dépôt de documentation. Vérifier l’adresse publique avant de désactiver son ancien workflow pages.yml. Définir la variable de dépôt TYPEERROR_AUTO_PAGES à true dans software-releases pour les exécutions automatiques. Le bouton manuel sans publish reste un essai. Le déploiement natif Pages associé à la branche reste géré par GitHub sur le dépôt détenteur de l’URL. En cas de problème, rétablir la source GitHub Actions et réactiver pages.yml.
