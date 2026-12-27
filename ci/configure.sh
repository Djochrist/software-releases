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
  read -rs -p "$1 : " password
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
if [[ -n "$folder" ]]; then
  dir="$HOME/Djochrist-Keys/Android/$folder"
  test -s "$dir/signing.jks" && test -s "$dir/certificate.pem" || exit 1
  base64 -w0 "$dir/signing.jks" | set_secret JKS_B64
  base64 -w0 "$dir/certificate.pem" | set_secret CERT_B64
  read_password "Mot de passe JKS $folder" JKS_PASSWORD
fi
echo 'Secrets enregistrés. Lancer le mode check et examiner la demande d’approbation.'
