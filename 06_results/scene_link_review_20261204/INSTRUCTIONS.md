# Scene-link review (50 pairs)

Open each image in `pairs/`. Left (A) and right (B) are two images that the audit linked as the
**same physical scene**. Decide, for each `PAIR-NN`, whether A and B show the same place.

Fill `review_sheet.csv`, column `decision`, with exactly one of:

- `SAME`: same physical scene (same background structures: buildings, trees, horizon, poles...).
  Camera pan, zoom, small viewpoint change, lighting or the drone's position may differ.
- `DIFFERENT`: different places, or only a generic resemblance (e.g. two different plain skies,
  two different tree lines).
- `UNSURE`: you cannot decide from the images (e.g. featureless sky in both).

Judge the background only, not the drone. Do not open `custodian/` until you have finished.
Optional: write a short reason in `note`. Expected time: 1-2 minutes per pair.

---

## بالعربي

في كل صورة داخل `pairs/` صورتان: A يساراً وB يميناً. نظام التدقيق اعتبرهما **نفس المشهد الحقيقي**.
اكتب في عمود `decision` في `review_sheet.csv` واحدة فقط:

- `SAME`: نفس المكان (نفس المباني/الأشجار/الأفق/الأعمدة)، حتى لو تحركت الكاميرا أو تغيّر التكبير أو الإضاءة أو مكان الطائرة.
- `DIFFERENT`: مكانان مختلفان، أو مجرد تشابه عام (سماء صافية في الحالتين مثلاً).
- `UNSURE`: لا يمكن الحكم من الصورتين (سماء بلا معالم مثلاً).

احكم على الخلفية فقط لا على الطائرة. لا تفتح مجلد `custodian/` قبل أن تنتهي.
