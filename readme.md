Készíts egy egyoldalas, böngészőben futó szimulációt (HTML + CSS + vanilla JavaScript, külső könyvtár nélkül), amely egy kontaktusalapú SI (Susceptible–Infected) fertőzésterjedési modellt vizualizál.

ÁLTALÁNOS CÉL
Legyen egy négyzet alakú pálya (canvas), amelyben N darab agent (pont) mozog. A szimuláció paraméterezhető legyen egy, a pálya alatt megjelenő beállító panelen keresztül. A modell futása vizuálisan követhető legyen.

GRAFIKAI FELÉPÍTÉS
- Felül: négyzet alakú canvas (alapértelmezett méret: 600x600 px).
- Alatta: paraméterpanel (form mezők + vezérlőgombok).
- Alatta vagy a panelen belül: élő statisztika (S, I, eltelt idő).

AGENTEK
- Minden agent körként jelenjen meg.
- Kezdetkor minden agent fekete (Susceptible, S).
- A kezdeti fertőzöttek száma (I0 paraméter) piros színnel jelenjen meg (Infected, I).
- SI modell: nincs gyógyulás, fertőzött agent fertőzött marad.

MOZGÁS
- Minden agent konstans sebességgel mozog.
- Mozgás időalapú legyen: x(t+dt) = x(t) + v * dt.
- requestAnimationFrame használata kötelező.
- A sebesség nagysága (|v|) minden agentnél konstans, a paraméterként megadott speed érték.
- A falakról való visszapattanás engedélyezett (irány invertálható).

AGENT-AGENT ÜTKÖZÉS
- Ütközés definíciója: két agent távolsága <= 2*r (körök érintkezése vagy átfedése).
- Ütközéskor megengedett az irányváltozás.
- A sebesség nagysága azonban nem változhat.
- Ütközés után a velocity vektor iránya módosítható, de minden esetben normalizálni kell, majd visszaskálázni a konstans speed értékre.
- Nem megengedett gyorsulás vagy lassulás.
- Nem lehet energiafelhalmozódás vagy sebességnövekedés floating point drift miatt.
- A rendszer nem tartalmaz gyorsulási komponenst.

FERTŐZÉSI MECHANIZMUS
- Ha egy fertőzött (I) és egy fogékony (S) agent ütközik,
- akkor a fogékony agent p valószínűséggel megfertőződik.
- p paraméter (0–1 vagy 0–100%).
- Fertőzés Bernoulli-próba alapján történjen.
- Egy ütközéspár egy frame-ben legfeljebb egyszer próbáljon fertőzni.

PARAMÉTEREK (a panelen állítható, default értékekkel)
1) N – agentek száma (default 100, min 10, max 500)
2) I0 – kezdeti fertőzöttek száma (default 1)
3) p – fertőzés valószínűség ütközéskor (default 0.30)
4) speed – agent sebesség (default 1.5 px per időegység)
5) radius – agent sugár (default 4 px)
6) pálya mérete (default 600 px)
7) opcionálisan random seed (ha egyszerűen implementálható)

VEZÉRLÉS
- Start/Apply: paraméterekkel újrainicializál és elindít.
- Pause/Resume.
- Reset: visszaállítja az alapértékeket és újrainicializál.

STATISZTIKA
- Élő kijelzés: S darab, I darab, eltelt idő (másodperc).
- Opcionálisan fertőzési események száma.

IMPLEMENTÁCIÓS ELVÁRÁSOK
- Egyetlen HTML fájlba szervezhető (inline CSS és JS megengedett).
- Tiszta, jól strukturált kód.
- Jól elnevezett változók (susceptibleCount, infectedCount, infectionProb stb.).
- Ütközés detektálás lehet O(N^2).
- Ne használj React/Vue vagy egyéb keretrendszert.

Add át:
- A teljes futtatható HTML kódot.
- A fájl tetején 5–8 soros rövid használati leírást kommentben.
