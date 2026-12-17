# CrazyGames – obálky a náhledová videa

Nástroje, kterými vznikly obálky a náhledová videa VOID SURVIVORS pro CrazyGames (17. 12. 2026).
Cesty v nich míří do pracovní složky Claude (`/root/build/...`), před dalším použitím je potřeba je upravit.

- `levi_shots.gd` – vyrenderuje leviatana přímo z modelu hry (Godot 4.7.2, Forward+) v póze útoku
  s otevřenou tlamou na průhledné pozadí. Záběry se zadávají v JSON (kamera, křivka těla, čelist, světla):
  `SHOTS=shots.json godot --path <projekt> --rendering-driver vulkan -s levi_shots.gd`
- `logo2.py` – tlustý logotyp VOID SURVIVORS písmem hry (Syncopate Bold), tmavý obrys, 3D hrana, O = černá díra.
- `cover2.py` – složí obálku (`land` 1920×1080, `port_v` 1080×1620 → zmenšit na 800×1200, `sq` 800×800):
  světlá mlhovina, leviatan, Seraphiel (ilustrace z výběru hrdiny + světelná křídla), švih kosy, záblesk střetu,
  horda očí, logo. Používá pomocné funkce z `cover.py` (první verze obálek).
- `make_preview.py` – náhledová videa 1920×1080 a 1080×1620, 18,6 s, bez zvuku: první snímek = obálka,
  pak sestřih skutečného hraní ze záznamů z 13. 12.

Proč takhle (rozbor nejhranějších her na CrazyGames, 17. 12.): světlé syté barvy (web je tmavý),
jedna velká postava/obličej, jasný okamžik akce, obří tlustý nápis čitelný i v malé dlaždici, málo prvků.
