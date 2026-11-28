Releasing a New Version
=======================

## GitHub Actions

Run **Release** from the fork's **Actions** tab to build the installable RPM.
Download `pan-transit-rpm` from the completed run, then install and launch the
`.noarch.rpm` on a Sailfish OS device.

For a release, set the same version in `Makefile`, `pan/__init__.py`, and
`rpm/harbour-pan-transit.spec`. Commit the release changes and push a matching
version tag such as `v1.2.1` to the fork. Bare tags such as `1.2` and `1.2.1`
also work. The tag must point to a commit containing the workflow. The build attaches the RPM to a draft GitHub
Release. Review the release notes and publish the draft after device testing.
Verify that the published release lists the intended `.noarch.rpm` and that
Harpoon can find it when given the fork's repository URL.

## Local release commands

```bash
# Update translations.
make pot
msgmerge -UN po/fi.po po/pan-transit.pot
emacs po/fi.po
tx push -s
tx push -tf --no-interactive -l fi
tx pull -a --minimum-perc=95
sed -i "s/charset=CHARSET/charset=UTF-8/" po/*.po
tools/check-translations
tools/check-translations | grep %
git add po/*.po po/*.pot; git status
git commit -m "Update translations"

# Check, test, do final edits and release.
make check; make test
emacs pan/__init__.py rpm/*.spec Makefile
emacs NEWS.md TODO.md
make rpm
rpmvalidation.sh rpm/*.noarch.rpm
install-rpm-on-jolla rpm/*.noarch.rpm
tools/release
```
