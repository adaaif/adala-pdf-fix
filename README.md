# Le « لا » retourné dans les PDF arabes faits avec Word

في ملفات PDF العربية المنشورة في بوابة «عدالة»، الصفحة تُقرأ سليمة، لكن النص الذي يخرج منها عند النسخ أو البحث
يقلب «لا» إلى «ال»: «الطلاق» تصير «الطالق». في هذا المستودع سبب العطب، وأداة واحدة تتحقق من أي ملف وتصلحه
دون أن تغيّر شيئا مما يظهر في الصفحة.

## Le défaut

Dans les PDF arabes du portail Adala (adala.justice.gov.ma), la page se lit bien. Mais le texte qui en sort à la
copie ou à la recherche retourne le « لا » en « ال ».

Pour le voir : ouvrez le Code de la famille dans un navigateur et tapez Ctrl+F.

| Le mot cherché | Résultats | Ce que le fichier contient |
|---|---|---|
| الطلاق | 0 | « الطالق », 57 fois |
| إلا | 0 | « إال », 60 fois |
| الأب | 0 | « األب », 62 fois |
| ثلاثة | 0 | « ثالثة », 11 fois |

Celui qui cherche un mot ne le trouve pas. Celui qui copie un article le colle avec ces fautes. Tout programme qui
lit le texte du fichier le reçoit ainsi : c'est vérifié avec les moteurs de Chrome (PDFium) et de Firefox (pdf.js),
avec Poppler et avec Ghostscript.

## Ce qui a été mesuré

| Date | Fichiers | Résultat |
|---|---|---|
| 19 novembre 2026 | 121 fichiers arabes du portail, dont 120 ont du texte | 120 sur 120 : 71 183 mots retournés sur 845 872 (8,4 %) |
| 7 décembre 2026 | les mêmes 121 fichiers | tous encore servis à l'octet près, donc inchangés |
| 7 décembre 2026 | les 14 fichiers arabes faits avec Word et mis en ligne du 30 novembre au 7 décembre | 14 sur 14 : 4 035 mots retournés sur 48 478 (8,3 %) |
| 14 décembre 2026 | les mêmes 121 fichiers | toujours servis à l'octet près, donc inchangés |
| 14 décembre 2026 | les 10 fichiers arabes mis en ligne depuis, du 7 au 9 décembre | 10 sur 10 : 15 997 mots retournés sur 185 105 (8,6 %) |

## La cause

Word écrit une ligne arabe glyphe par glyphe, dans l'ordre où l'œil la voit. Un glyphe qui dessine deux lettres, le
lam-alif, est relié à ses deux lettres dans l'ordre de lecture (table ToUnicode de la police). Les programmes qui
copient le texte retournent la ligne lettre par lettre pour la remettre dans l'ordre : la paire en sort retournée.

## La réparation

Un seul script, `fix_tounicode.py`. Il écrit la paire dans l'autre sens dans les tables ToUnicode du fichier. La
page est dessinée comme avant, aucun glyphe ne bouge : seul change ce que rendent une copie ou une recherche.

```
pip install pikepdf

# un fichier est-il touché ? (code de sortie 1 si oui)
python3 fix_tounicode.py --verifier fichier.pdf

# réparer un fichier
python3 fix_tounicode.py entree.pdf sortie.pdf

# réparer un dossier entier, vers un autre dossier
python3 fix_tounicode.py --dossier entree/ sortie/
```

L'original n'est jamais écrasé. Un fichier déjà réparé est reconnu et laissé tel quel : on peut repasser le script
sans risque.

### Ce qui a été vérifié

- **19 novembre 2026, 120 fichiers.** Après réparation, il reste 2 mots retournés sur 71 183, et les pages sont
  identiques au pixel près. Essayé avec PDFium, pdf.js et Poppler.
- **7 décembre 2026, 15 fichiers** (les 14 ci-dessus et un rapport fait avec InDesign, qui a le même défaut). Les
  séquences qui n'existent pas en arabe (« األ », « اإل », « اآل », « اال ») passent de 5 373 à 1, les « لا »
  lus de 106 à 5 656, et les 45 pages comparées sont identiques. Les 15 fichiers sont traités en moins d'une seconde.
- **14 décembre 2026, 10 fichiers** (neuf faits avec Word, et le rapport de la Cour des comptes pour 2025-2026, 411
  pages, écrit par PDFium). Les mêmes séquences passent de 9 805 à 0, les « لا » lus de 480 à 9 500, et les 465 pages
  sont identiques au pixel près. Dans le rapport de la Cour des comptes, « خلال » passe de 0 résultat à 799.

### Ce qui n'a pas été essayé

- Adobe Reader et Acrobat. À vérifier sur une copie avant d'adopter le script.
- Les fichiers scannés n'ont pas de texte : le script n'y change rien.

## Pour l'équipe qui publie les fichiers

1. Réparer les fichiers déjà en ligne : `--dossier` sur le dossier des originaux, puis remplacer.
2. Avant chaque publication : `--verifier` sur le fichier. S'il est touché, le réparer, puis publier la sortie.
3. Si la chaîne d'export change un jour (autre version de Word, autre outil), `--verifier` reste le contrôle.

## Pour ceux qui lisent ces fichiers par programme

Réparez le PDF avant d'en extraire le texte. Ne corrigez pas le texte après coup : « ثالثة » (troisième) est un
vrai mot, et rien dans le texte seul ne dit qu'il fallait lire « ثلاثة » (trois).

## Licence

MIT. À reprendre librement. Questions et corrections : contact@3adala.com.
