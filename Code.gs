/**
 * BELLESAVON — Sincronizare prin Google Drive (Google Apps Script)
 * ==================================================================
 * Acest script rulează GRATUIT pe infrastructura Google, sub contul tău
 * Google. Nu ai nevoie de niciun server propriu, cont plătit sau
 * întreținere — Google găzduiește totul.
 *
 * CE FACE
 * -------
 * Păstrează UN SINGUR fișier JSON, în Google Drive-ul tău, cu toate
 * datele BELLESAVON (materiale, rețete, loturi de producție).
 * Telefonul și calculatorul, fiecare INDEPENDENT (nu trebuie să fie
 * pornite în același timp sau pe aceeași rețea WiFi), pot:
 *   - trimite (POST) datele lor, care înlocuiesc conținutul din cloud;
 *   - aduce (GET) datele din cloud, care înlocuiesc datele locale.
 *
 * La fel ca la sincronizarea prin WiFi: NU se combină automat două
 * seturi de date editate separat — e o suprascriere completă, într-o
 * singură direcție, aleasă de tine de fiecare dată.
 *
 * INSTALARE (o singură dată, ~3 minute)
 * --------------------------------------
 * 1. Mergi la https://script.google.com (cu contul tău Google) →
 *    „Proiect nou” / „New project”.
 * 2. Șterge codul din editor (Code.gs) și lipește TOT conținutul acestui
 *    fișier în locul lui.
 * 3. Mai jos, schimbă valoarea CHEIE_SECRETA cu un cuvânt/cod ales de
 *    tine — funcționează ca o parolă simplă. Oricine cunoaște acest URL
 *    ȘI această cheie poate citi/scrie peste datele tale, deci alege
 *    ceva doar al tău și nu-l distribui public.
 * 4. Sus, „Deploy” / „Implementare” → „New deployment” / „Implementare
 *    nouă” → tipul „Web app” / „Aplicație web”.
 *      - „Execute as” / „Se execută ca”: Me (contul tău)
 *      - „Who has access” / „Cine are acces”: Anyone / Oricine
 *    Apasă „Deploy”, acceptă permisiunile cerute (acces la Drive-ul tău,
 *    necesar ca scriptul să poată salva fișierul de sincronizare).
 * 5. Copiază URL-ul afișat (arată cam așa:
 *      https://script.google.com/macros/s/AKfycb.../exec
 *    ) — aceasta e adresa pe care o introduci în tabul de Sincronizare,
 *    atât pe telefon cât și pe desktop, la „Sincronizare prin Cloud”.
 *
 * Dacă modifici mai târziu codul, trebuie să faci un nou „New deployment”
 * (sau să editezi implementarea existentă din „Manage deployments”) ca
 * schimbarea să se aplice — editarea codului singură NU actualizează
 * automat URL-ul deja publicat.
 *
 * UNDE SE SALVEAZĂ DATELE
 * ------------------------
 * Într-un fișier text numit "bellesavon_sync.json", creat automat în
 * rădăcina propriului tău Google Drive, prima dată când trimiți date.
 * Poți să-l vezi oricând în Drive — e doar text simplu (JSON), nimic
 * ascuns.
 */

var CHEIE_SECRETA = "schimba-aici-codul-tau";   // <-- schimbă cu ceva al tău
var NUME_FISIER = "bellesavon_sync.json";

function doGet(e) {
  var cheie = (e.parameter && e.parameter.cheie) || "";
  if (cheie !== CHEIE_SECRETA) {
    return jsonResponse({ ok: false, error: "Cheie secretă greșită sau lipsă." });
  }
  if (e.parameter && e.parameter.action === "ping") {
    return jsonResponse({ ok: true, nume: "BELLESAVON Cloud Sync", ora: new Date().toISOString() });
  }
  var fisier = gasesteSauCreeazaFisier();
  var continut = fisier.getBlob().getDataAsString("UTF-8");
  if (!continut || continut.trim() === "") continut = "{}";
  return ContentService.createTextOutput(continut).setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  var cheie = (e.parameter && e.parameter.cheie) || "";
  if (cheie !== CHEIE_SECRETA) {
    return jsonResponse({ ok: false, error: "Cheie secretă greșită sau lipsă." });
  }
  try {
    var payload = e.postData.contents;
    JSON.parse(payload); // doar validare — aruncă eroare dacă nu e JSON valid
    var fisier = gasesteSauCreeazaFisier();
    fisier.setContent(payload);
    return jsonResponse({ ok: true, salvat_la: new Date().toISOString() });
  } catch (err) {
    return jsonResponse({ ok: false, error: String(err) });
  }
}

function gasesteSauCreeazaFisier() {
  var fisiere = DriveApp.getFilesByName(NUME_FISIER);
  if (fisiere.hasNext()) {
    return fisiere.next();
  }
  return DriveApp.createFile(NUME_FISIER, "{}", MimeType.PLAIN_TEXT);
}

function jsonResponse(obj) {
  // Apps Script Web Apps nu permit setarea codului HTTP de status direct
  // (răspunsul e mereu 200 dacă scriptul nu aruncă o eroare necontrolată);
  // eroarea se comunică prin câmpul "ok"/"error" din JSON, pe care
  // aplicațiile client (telefon/desktop) îl verifică explicit.
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
