# Sincronizare BELLESAVON prin Cloud (Google Drive)

## Ce este

Spre deosebire de sincronizarea prin WiFi (unde telefonul și calculatorul
trebuie să fie pornite în același timp, pe aceeași rețea), sincronizarea
prin Cloud folosește un mic loc comun în Google Drive-ul tău. Telefonul și
desktopul **funcționează complet independent** unul de celălalt — poți
trimite date de pe telefon dimineața, iar seara, de pe alt WiFi, calculatorul
le poate aduce.

Este **gratuită**, rulează pe infrastructura Google (Google Apps Script),
sub contul tău Google — nu ai nevoie de server propriu, cont plătit sau
întreținere.

⚠️ La fel ca la sincronizarea prin WiFi: **nu se combină automat** două
seturi de date editate separat. „Trimite” suprascrie complet ce era în
cloud; „Adu” suprascrie complet ce era local. Alege direcția cu grijă.

## Instalare (o singură dată, ~3 minute)

1. Mergi la **[script.google.com](https://script.google.com)**, autentifică-te
   cu contul tău Google, apasă **„Proiect nou”**.
2. Șterge tot codul din editor (`Code.gs`) și lipește **tot conținutul**
   fișierului `Code.gs` din această arhivă, în locul lui.
3. În codul lipit, caută linia:
   ```
   var CHEIE_SECRETA = "schimba-aici-codul-tau";
   ```
   și înlocuiește textul cu un cuvânt/cod **ales de tine** — funcționează ca
   o parolă simplă. Oricine cunoaște adresa URL **și** această cheie poate
   citi sau suprascrie datele tale, deci alege ceva doar al tău și nu-l
   distribui public.
4. Sus, în meniu: **„Deploy” (Implementare)** → **„New deployment”
   (Implementare nouă)** → tipul **„Web app” (Aplicație web)**.
   - **„Execute as” (Se execută ca):** Me / Eu (contul tău)
   - **„Who has access” (Cine are acces):** Anyone / Oricine
5. Apasă **„Deploy”**. Google îți va cere să confirmi permisiunile — e
   normal, scriptul are nevoie de acces la Drive-ul tău ca să poată salva
   fișierul de sincronizare. Confirmă (e propriul tău script, sub propriul
   tău cont).
6. Copiază URL-ul afișat — arată cam așa:
   ```
   https://script.google.com/macros/s/AKfycb.../exec
   ```

## Configurare în cele două aplicații

- **Pe telefon:** tab **🔄 Sync** → secțiunea „☁ Sincronizare prin Cloud” →
  lipești URL-ul și cheia aleasă la pasul 3.
- **Pe desktop:** tab **„📱 Sincronizare telefon”** → secțiunea „☁
  Sincronizare prin Cloud” → aceleași URL și cheie. Se salvează local, nu
  trebuie retastate la fiecare pornire.

Apoi, în oricare din aplicații: **„Testează conexiunea”**, apoi **„⬆
Trimite → cloud”** sau **„⬇ Adu ← cloud”**, după cum ai nevoie.

## Unde se salvează efectiv datele

Într-un fișier text simplu, `bellesavon_sync.json`, creat automat în
rădăcina propriului tău Google Drive, la prima trimitere. Poți să-l vezi
oricând acolo — e doar JSON simplu, nimic ascuns sau criptat.

## Dacă modifici scriptul mai târziu

Editarea codului în script.google.com **nu** actualizează automat URL-ul
deja publicat. Trebuie fie să faci un nou **„New deployment”**, fie să
editezi implementarea existentă din **„Manage deployments” → creion (edit)
→ New version → Deploy**.

## Depanare

- **„Cheie secretă greșită sau lipsă”** → verifică să ai exact aceeași
  cheie în script (`CHEIE_SECRETA`), pe telefon și pe desktop — spații sau
  litere mari/mici contează.
- **Eroare de rețea / nu se conectează** → verifică că URL-ul se termină
  cu `/exec` (nu `/dev`), și că ai ales „Anyone” la „Who has access” la
  publicare.
- **Ai republicat scriptul și nu mai merge** → dacă ai creat o implementare
  nouă (nu ai editat-o pe cea veche), URL-ul se schimbă — actualizează-l în
  ambele aplicații.
- **Vrei să ștergi tot și s-o iei de la capăt** → șterge fișierul
  `bellesavon_sync.json` direct din Google Drive; scriptul îl recreează gol
  la următoarea trimitere.
