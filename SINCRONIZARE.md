# Sincronizare BELLESAVON — telefon ↔ desktop

## Cum funcționează

Aplicația desktop poate porni un mic server local (doar pe rețeaua ta WiFi
de acasă, nu pe internet). Aplicația de telefon se conectează la acel
server și poate:

- **Trimite telefon → desktop** — ia toate datele din telefon (materiale,
  rețete, loturi de producție) și le trimite pe desktop, unde **înlocuiesc
  complet** ce era acolo.
- **Adu desktop → telefon** — ia toate datele de pe desktop și le aduce în
  telefon, unde **înlocuiesc complet** ce era în telefon.

⚠️ Nu este o combinare (merge) inteligentă a datelor — este o suprascriere
completă, într-o singură direcție, aleasă de tine. E simplu și predictibil,
dar are o consecință importantă: **dacă ai editat lucruri diferite pe ambele
părți de la ultima sincronizare, una dintre variante se pierde**. Cel mai
sigur mod de lucru: alege UN singur loc "principal" unde editezi de obicei
(ex: desktop), și sincronizează din când în când spre celălalt.

## Pași

### 1. Pe desktop (calculator)

1. Deschide `bellesavon_studio.py`.
2. Mergi la tabul **„📱 Sincronizare telefon”**.
3. Apasă **„▶ Pornește server”**. Va apărea o adresă de forma
   `http://192.168.1.23:8765` — asta e adresa calculatorului tău în rețeaua
   WiFi curentă.
4. Lasă fereastra deschisă cât timp vrei să sincronizezi (serverul se oprește
   automat când închizi aplicația, sau apeși „■ Oprește server”).

### 2. Pe telefon

1. Asigură-te că telefonul e conectat la **aceeași rețea WiFi** ca și
   calculatorul (nu date mobile).
2. Deschide aplicația BELLESAVON (instalată ca PWA, conform
   `CITESTE-MA-ANDROID.md`).
3. Mergi la tabul **„🔄 Sync”**.
4. Introdu adresa afișată pe desktop (ex: `http://192.168.1.23:8765`) — fie
   tastând-o, fie apăsând **„📷 Scanează cod QR”** și îndreptând camera spre
   codul QR afișat pe desktop (dacă desktopul are pachetul opțional `qrcode`
   instalat — vezi mai jos).
5. Apasă **„Testează conexiunea”** — dacă apare „✓ Conectat”, ești gata.
6. Alege direcția:
   - **⬆ Trimite telefon → desktop** dacă ai lucrat pe telefon și vrei să
     duci acele date pe calculator.
   - **⬇ Adu desktop → telefon** dacă vrei ca telefonul să aibă exact ce
     este pe calculator.

## Codul QR (opțional)

Pe desktop, tabul de sincronizare poate afișa adresa serverului și ca un cod
QR, ca să nu mai tastezi nimic pe telefon — doar scanezi. E o funcție
**opțională**, care nu afectează restul aplicației (care rămâne fără
dependențe externe):

- Pentru a activa codul QR pe desktop: `pip install qrcode` (o singură
  dată). Dacă nu-l instalezi, tabul arată un mesaj clar și în continuare
  poți folosi „Copiază adresa”.
- Pentru a scana pe telefon: Chrome pe Android are un scaner de coduri QR
  încorporat (`BarcodeDetector`), fără nicio aplicație/librărie
  suplimentară. Apasă „📷 Scanează cod QR” în tabul Sync, permite accesul
  la cameră și îndreaptă-o spre ecranul desktopului.
- **Limitare cunoscută**: accesul la cameră din browser necesită, de
  regulă, o conexiune sigură (https) sau ca pagina să fie deschisă de pe
  `localhost`. Dacă deschizi aplicația direct dintr-un fișier local sau
  de pe o adresă IP simplă prin http, e posibil ca browserul să blocheze
  accesul la cameră — în acest caz, introdu adresa manual (tastând-o sau
  copiind-o din clipboard, dacă ai copiat-o pe desktop cu „Copiază
  adresa”).

## De ce nu se face automat / în fundal

Aplicația a fost construită intenționat fără cont online și fără server
extern — toate datele rămân pe dispozitivele tale, locale. Sincronizarea
„la cerere”, pe WiFi local, prin apăsarea unui buton, e modul cel mai simplu
de a păstra acest principiu fără să introducă dependențe externe sau costuri
de hosting.

## Depanare

- **„Nu s-a putut conecta”** → verifică: (1) serverul e pornit pe desktop,
  (2) telefonul și calculatorul sunt pe același WiFi, (3) adresa IP
  introdusă pe telefon e exact cea afișată pe desktop (IP-ul se poate
  schimba dacă routerul reatribuie adrese — repornește serverul și copiază
  adresa din nou dacă a trecut mult timp).
- **Firewall-ul Windows/Mac blochează conexiunea** → la prima pornire a
  serverului, sistemul de operare poate cere permisiunea de a permite
  Python-ului să accepte conexiuni în rețea — acceptă (doar rețele private).
- **Portul 8765 e ocupat** → schimbă portul din câmpul „Port” înainte de a
  porni serverul (orice număr între 1024 și 65535 merge, ex: 8080).
