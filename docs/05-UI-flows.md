---
tags: [projecten, rubio-bv, docs, ui]
created: 2026-12-17
related: "[[README]] [[02-API-spec]] [[03-Taken-per-stap]]"
---

# 05 — UI-flows

> Twee gebruikers met totaal andere context. De **bezoeker** staat op een feest of zit de dag erna in de zetel, met één hand en een telefoon; hij wil in < 30 s zijn foto's zien en heeft geen geduld voor accounts. De **organisator** zit achter een laptop met 2000 foto's op een SD-kaart en wil zeker zijn dat alles verwerkt is, dat het juridisch klopt, en dat bezoekers de QR vinden.
>
> Klikbare mockups: https://claude.ai/artifact/HAkWb4ntmJ1WBBuJWSYZmu (RUBIO-huisstijl, per scherm op ▶ Play klikken).

---

## A. Bezoeker — mobiele webpagina `/e/{slug}`

### Ontwerpprincipes
1. **Geen account, geen app-installatie.** QR → browser → klaar. (Flutter-app is later een extra, geen vereiste.)
2. **Eén primaire actie per scherm**, duimbereik onderaan.
3. **Vertrouwen vóór de camera.** Mensen scannen hun gezicht pas als ze snappen wat er gebeurt. Daarom: korte uitleg in 3 punten, de volledige tekst uitklapbaar, en expliciet "je selfie wordt niet bewaard".
4. **Fouten zijn tips, geen fouten.** "We zien twee gezichten — zorg dat je alleen in beeld bent" i.p.v. "Error 422".
5. **Eerlijk over onzekerheid.** Resultaten splitsen in *"Dit ben jij"* en *"Misschien jij"*, zodat een vals positief niet als bug voelt maar als suggestie.
6. **Privacy-acties altijd zichtbaar:** "verwijder mij van deze foto" en "toestemming intrekken".

### Flow

```
QR scannen
   │
[1] Event-landing ─── event gesloten? ──► [1b] "Zoeken is gesloten op …" + contact organisator
   │ "Vind mijn foto's"
[2] Toestemming ── weiger ──► [2b] "Geen probleem" + uitleg: zonder scan kan je niet zoeken
   │ ☑ akkoord → "Doorgaan"
[3] Selfie (live camera, ovaal kader, automatische kwaliteitscheck)
   │   camera geweigerd ──► [3b] "Kies een selfie uit je galerij" (file input)
   │ foto genomen → preview "Gebruik deze" / "Opnieuw"
[4] Zoeken… (2–5 s, voortgang met geruststellende tekst)
   │   fout NO_FACE / MULTIPLE / TOO_SMALL ──► [4b] tip + "Opnieuw proberen" (terug naar 3)
   │   0 resultaten ──► [4c] "Nog niets gevonden" + tips + "foto's worden nog toegevoegd tot …"
[5] Resultaten
   │   ├─ sectie "Dit ben jij (23)"  ── grid 3 kolommen
   │   ├─ sectie "Misschien jij (6)" ── ingeklapt / gedimd
   │   ├─ sticky balk: "Selecteer" · "Alles downloaden (23)"
   │   └─ footer: "Nieuwe selfie" · "Toestemming intrekken"
[6] Fotodetail (swipe links/rechts)
       ├─ Downloaden (origineel) · Delen (Web Share API)
       └─ "Dit ben ik niet" (verbergt lokaal) · "Verwijder deze foto" (verzoek → organisator)
```

### Schermdetails & randgevallen

| Scherm | Inhoud | Randgevallen |
|---|---|---|
| 1 Landing | cover, naam, datum, organisator, "1.840 foto's", grote knop | foto's nog in verwerking → "Er komen nog foto's bij" |
| 2 Toestemming | 3 bullets: *wat* (we vergelijken je gezicht met de foto's van dit event), *wat niet* (selfie niet bewaard, enkel voor dit event), *hoe lang* (foto's online tot [datum]) + "Lees volledige tekst" + niet-voorafgevinkte checkbox | consent-versie gewijzigd (409) → tekst herladen |
| 3 Selfie | frontcamera, ovaal, live hints ("dichterbij", "meer licht"), sluiterknop | iOS: `playsinline` vereist; desktop zonder camera → file input |
| 4 Zoeken | animatie + "We vergelijken met 1.840 foto's" | timeout > 15 s → "Druk het even, probeer opnieuw" |
| 5 Resultaten | groepering, aantal, sortering op tijd | > 200 resultaten → lazy load; sessie verlopen → terug naar 3 |
| 6 Detail | groot beeld, acties | download op iOS → open in nieuw tabblad of Web Share "Bewaar afbeelding" |

### Microcopy (voorstel)
- Knop landing: **"Vind mijn foto's"**
- Toestemming checkbox: *"Ik geef toestemming om mijn gezicht te vergelijken met de foto's van dit event."*
- Selfie: *"Kijk recht in de camera, alleen jij in beeld."*
- Geen gezicht: *"We zien geen gezicht. Zorg voor licht van voren en hou je telefoon op ooghoogte."*
- Meerdere: *"We zien meer dan één gezicht. Neem een selfie waar alleen jij op staat."*
- 0 resultaten: *"We vonden je nog niet. Probeer een selfie zonder zonnebril of pet, of kom later terug: de organisator voegt nog foto's toe."*

---

## B. Organisator — dashboard `/dashboard`

### Ontwerpprincipes
1. **Status eerst.** Elke eventkaart toont in één blik: draft / live / gesloten, aantal foto's, verwerking %, verwijderverzoeken.
2. **Begeleide setup.** Event aanmaken = korte wizard, met de juridische velden (bewaartermijn, toestemmingstekst) verplicht en vooraf ingevuld met goede defaults — de organisator hoeft geen jurist te zijn.
3. **Upload moet "fire & forget" voelen.** Drag & drop van een hele map, voortgang zichtbaar, tab mag dicht (verwerking gaat door op de server), mislukte bestanden met 1 klik opnieuw.
4. **Publiceren met checklist.** Knop "Live zetten" toont wat nog ontbreekt.
5. **Zelf testen.** "Test als bezoeker" laat de organisator zichzelf scannen → vertrouwen in het product vóór hij de QR verspreidt.
6. **Het verspreiden is deel van het product.** QR-affiche (A4/A3 pdf), link, tekst voor sociale media.

### Navigatie
```
Sidebar:  Events · (later: Team, Facturatie) · Account
Event-pagina tabs:  Overzicht · Foto's · Delen · Verzoeken (badge) · Instellingen
```

### Flow: nieuw event tot live
```
[Events-lijst] ── "+ Nieuw event"
   │
[Wizard 1/3] Naam, datum(s), locatie, coverfoto (optioneel)
[Wizard 2/3] Privacy: bewaartermijn (default 90 dagen), zoeken open tot (default 30 dagen), toestemmingstekst (template, aanpasbaar, versie)
[Wizard 3/3] Albums aanmaken (default: 1 album "Alle foto's")
   │
[Event · Foto's]  drag & drop → uploadpaneel (per album) → verwerking live
   │
[Event · Overzicht] Checklist: ✓ foto's verwerkt ✓ bewaartermijn ✓ toestemming ○ zelf getest → "Live zetten"
   │
[Event · Delen] QR + link + affiche downloaden
   │
(tijdens/na event) Overzicht: zoekopdrachten, % met resultaat, downloads · Verzoeken afhandelen
```

### Schermdetails

| Scherm | Belangrijkste elementen |
|---|---|
| Events-lijst | kaarten of tabel: naam, datum, statuslabel, foto's, verwerking-balk, zoekopdrachten, badge verzoeken |
| Event-overzicht | 4 KPI-tegels (foto's, gezichten, zoekopdrachten, downloads), go-live checklist, recente activiteit, bewaartermijn-aftelling ("foto's worden gewist op 4 okt") |
| Foto's | album-tabs, upload-zone bovenaan, grid met badges (aantal gezichten, ⚠ mislukt, 👁 verborgen), filters, bulkacties |
| Delen | grote QR, link kopiëren, affiche-preview (A4/A3), voorbeeldtekst voor Instagram/Facebook |
| Verzoeken | lijst: thumbnail, datum, reden, knoppen "Verwijderd laten" / "Terugzetten" |
| Instellingen | gegevens, bewaartermijn, toestemmingstekst (wijziging = nieuwe versie), event sluiten, event verwijderen (met bevestiging door naam te typen) |

---

## Visuele richtlijnen (startpunt)

- Bezoeker: licht, warm, foto's zijn de held. Grote koppen, 16 px minimum, knoppen ≥ 48 px hoog.
- Dashboard: neutraal, dichter, data-gericht. Statuskleuren: groen = live, grijs = draft, oranje = aandacht (verwerking/verzoek), rood = fout.
- Toegankelijkheid: contrast AA, alles bedienbaar met toetsenbord (dashboard), alt-teksten, geen info enkel via kleur.
- Merknaam/organisator-branding: in stap 3 enkel cover + naam; eigen kleuren per organisator is een latere (betaalde?) optie.
