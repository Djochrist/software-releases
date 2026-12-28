#!/usr/bin/env bash
# À exécuter uniquement sur le poste personnel Ubuntu, après lecture du script.
set -euo pipefail
set +x
repo=Djochrist/software-releases
app=${1:-}
case "$app" in
  uptone) folder=Uptone ;;
  sansfiltre) folder=SansFiltre ;;
  typeerror) folder='' ;;
  *) echo "Usage : bash ci/configure.sh uptone|sansfiltre|typeerror"; exit 1 ;;
esac
environment=signature-$app
endpoint="repos/$repo/environments/$environment"
test "$(gh api user --jq .login)" = Djochrist
if [[ "$(gh api repos/$repo/branches/main --jq .protected)" != true ]]; then
  read -r -p 'Bloquer suppression et push forcé de main sur software-releases ? [oui/non] ' choice
  test "$choice" = oui
  gh api -X POST "repos/$repo/rulesets" --silent --input - <<'JSON'
{"name":"Préserver main","target":"branch","enforcement":"active","conditions":{"ref_name":{"include":["refs/heads/main"],"exclude":[]}},"rules":[{"type":"deletion"},{"type":"non_fast_forward"}]}
JSON
  test "$(gh api repos/$repo/branches/main --jq .protected)" = true
fi
if ! gh api "repos/$repo/environments" --paginate --jq '.environments[].name' | grep -Fxq "$environment"; then
  gh api -X PUT "$endpoint" --input - --silent <<'JSON'
{"reviewers":[{"type":"User","id":162450948}],"prevent_self_review":false,"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}
JSON
  gh api -X POST "$endpoint/deployment-branch-policies" -f name=main -f type=branch --silent
fi
gh api "$endpoint" | python3 -c '
import sys,json
e=json.load(sys.stdin)
rules=e["protection_rules"]
if not (e["deployment_branch_policy"]["custom_branch_policies"] and any(
    r["type"]=="required_reviewers" and [a["reviewer"]["login"] for a in r["reviewers"]]==["Djochrist"]
    for r in rules)): sys.exit("Approbation par Djochrist requise")'
test "$(gh api "$endpoint/deployment-branch-policies" --paginate --jq '.branch_policies[]|.type+"/"+.name')" = branch/main
set_secret() { gh secret set "$1" --repo "$repo" --env "$environment"; }
read_password() {
  local password
  IFS= read -rs -p "$1 : " password
  echo >&2
  test -n "$password"
  printf '%s' "$password" | set_secret "$2"
}
if [[ ${2:-} == --publication ]]; then
  if [[ -n "$folder" ]]; then
    read -r -p 'Identifiant Android de production (applicationId) : ' package
    [[ "$package" =~ ^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$ ]]
    printf '%s' "$package" | set_secret ANDROID_PACKAGE
  fi
  read_password 'Jeton limité à software-releases, Contents en écriture' PUBLISH_TOKEN
  exit 0
fi
if [[ ${2:-} == --android-only ]]; then
  test -n "$folder" || exit 1
  echo "Destination : $repo / $environment. Seuls les quatre secrets Android seront actualisés."
  read -r -p 'Confirmer le nom de cet environnement : ' confirmation
  test "$confirmation" = "$environment"
elif [[ -z ${2:-} ]]; then
  export GNUPGHOME="$HOME/Djochrist-Keys/GPG/production"
  fingerprint=25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060
  gpg --export "$fingerprint" | cmp - docs/release.gpg
  echo "Destination : $repo / $environment. Les clés privées seront confiées à GitHub Actions."
  read -r -p 'Saisir le nom de cet environnement pour confirmer : ' confirmation
  test "$confirmation" = "$environment"
  GPG_TTY=$(tty)
  export GPG_TTY
  encoded=$(gpg --pinentry-mode loopback --armor --export-secret-keys "$fingerprint" | base64 -w0)
  test -n "$encoded"
  printf '%s' "$encoded" | set_secret GPG_B64
  unset encoded
  read_password 'Phrase de passe GPG' GPG_PASSWORD
else
  exit 1
fi
if [[ -n "$folder" ]]; then
  dir="$HOME/Djochrist-Keys/Android/$folder"
  test -s "$dir/signing.jks" && test -s "$dir/certificate.pem" || exit 1
  IFS= read -rs -p "Mot de passe du fichier signing.jks de $folder : " password
  echo
  test -n "$password"
  args=(-keystore "$dir/signing.jks" -storetype JKS -alias "$app" -storepass:env CI_JKS_PASSWORD)
  tmp=$(mktemp -d)
  trap 'rm -f "$tmp/store.der" "$tmp/reference.der"; rmdir "$tmp"' EXIT
  CI_JKS_PASSWORD="$password" keytool -exportcert "${args[@]}" -file "$tmp/store.der" || {
    echo "Ouverture impossible. Vérifier le mot de passe du magasin et l’alias $app."; exit 1; }
  openssl x509 -in "$dir/certificate.pem" -outform DER -out "$tmp/reference.der"
  cmp -s "$tmp/store.der" "$tmp/reference.der" || {
    echo "Le certificat local ne correspond pas au magasin. Aucun secret Android transmis."; exit 1; }
  IFS= read -rs -p "Mot de passe de la clé privée $app (Entrée si identique au fichier JKS) : " key_password
  echo
  key_password=${key_password:-$password}
  CI_JKS_PASSWORD="$password" CI_KEY_PASSWORD="$key_password" keytool -certreq "${args[@]}" -keypass:env CI_KEY_PASSWORD >/dev/null || {
    echo "Signature impossible. Vérifier le mot de passe de la clé privée. Aucun secret Android transmis."; exit 1; }
  echo "Clé et certificat vérifiés localement."
  base64 -w0 "$dir/signing.jks" | set_secret JKS_B64
  base64 -w0 "$dir/certificate.pem" | set_secret CERT_B64
  printf '%s' "$password" | set_secret JKS_PASSWORD
  printf '%s' "$key_password" | set_secret JKS_KEY_PASSWORD
  unset password key_password
fi
echo 'Secrets enregistrés. Lancer le mode check et examiner la demande d’approbation.'
